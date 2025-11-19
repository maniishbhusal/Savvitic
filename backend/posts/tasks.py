"""
Celery tasks for importing Reddit saved posts.
"""

import logging
import time
from datetime import datetime

from celery import shared_task
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from authentication.utils import get_valid_reddit_token
from subscriptions.exceptions import UsageLimitExceeded
from .models import ImportJob, SavedPost
from .reddit_client import RedditAPIClient, RedditAPIError

User = get_user_model()
logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def import_reddit_saves_task(self, user_id: int, import_job_id: int, incremental: bool = False):
    """
    Celery task to import Reddit saved posts for a user.
    Handles pagination, rate limiting, and subscription limits.

    Args:
        user_id: ID of the user
        import_job_id: ID of the ImportJob to track progress
        incremental: If True, only fetch new posts since last sync

    Returns:
        dict: Summary of import results
    """
    start_time = time.time()

    try:
        # Get user and import job
        user = User.objects.select_related("subscription").get(id=user_id)
        import_job = ImportJob.objects.get(id=import_job_id)

        sync_type = "incremental" if incremental else "full"
        logger.info(
            f"Starting {sync_type} Reddit saves import for user {user.username} (job {import_job_id})",
            extra={"user_id": user_id, "job_id": import_job_id, "incremental": incremental},
        )

        # Mark job as started
        import_job.mark_started()

        # Get valid Reddit token (auto-refreshes if needed)
        try:
            access_token = get_valid_reddit_token(user)
        except ValueError as e:
            error_msg = f"Reddit authentication error: {str(e)}"
            logger.error(error_msg, extra={"user_id": user_id})
            import_job.mark_failed(error_msg)
            return {"success": False, "error": error_msg}

        # Initialize Reddit client
        reddit_client = RedditAPIClient(access_token)

        # Fetch user's Reddit username (use regular username)
        reddit_username = user.username

        # Track import stats
        total_fetched = 0
        total_saved = 0
        total_failed = 0
        after_cursor = None
        has_more = True
        reached_synced_post = False  # Track if we've reached previously synced content

        # First, get total count estimate
        logger.info("Fetching first batch to estimate total items...")
        try:
            first_batch = reddit_client.fetch_saved_posts(
                reddit_username, limit=100, after=None
            )
            # Update total estimate (we'll refine this as we go)
            import_job.total_items = len(first_batch["items"])
            import_job.save(update_fields=["total_items"])

            # Process first batch immediately
            saved, failed, should_stop = _process_batch(
                user, first_batch["items"], import_job, incremental
            )
            total_saved += saved
            total_failed += failed
            total_fetched += len(first_batch["items"])
            reached_synced_post = should_stop

            after_cursor = first_batch["after"]
            has_more = first_batch["has_more"]

            logger.info(
                f"Processed first batch: {saved} saved, {failed} failed",
                extra={"user_id": user_id, "job_id": import_job_id},
            )

        except RedditAPIError as e:
            error_msg = f"Reddit API error: {str(e)}"
            logger.error(error_msg, exc_info=True, extra={"user_id": user_id})
            import_job.mark_failed(error_msg)
            return {"success": False, "error": error_msg}

        # Continue fetching remaining batches
        batch_count = 1
        while has_more and after_cursor and not reached_synced_post:
            batch_count += 1

            # Check subscription limit before fetching more
            can_import_more = user.subscription.can_import_more_posts(count=100)
            if not can_import_more:
                logger.info(
                    f"User {user.username} reached subscription limit at {total_saved} posts",
                    extra={"user_id": user_id, "tier": user.subscription.tier},
                )
                # Mark as completed (partial import is success)
                import_job.mark_completed()
                return {
                    "success": True,
                    "total_fetched": total_fetched,
                    "total_saved": total_saved,
                    "total_failed": total_failed,
                    "limit_reached": True,
                    "message": f"Import stopped: subscription limit reached ({user.subscription.tier} tier)",
                }

            # Fetch next batch
            try:
                logger.debug(
                    f"Fetching batch {batch_count} (after: {after_cursor})",
                    extra={"user_id": user_id, "job_id": import_job_id},
                )

                batch_data = reddit_client.fetch_saved_posts(
                    reddit_username, limit=100, after=after_cursor
                )

                # Update total estimate
                import_job.total_items = total_fetched + len(batch_data["items"])
                import_job.save(update_fields=["total_items"])

                # Process batch
                saved, failed, should_stop = _process_batch(
                    user, batch_data["items"], import_job, incremental
                )
                total_saved += saved
                total_failed += failed
                total_fetched += len(batch_data["items"])
                reached_synced_post = should_stop

                # Stop if we've reached previously synced content (incremental sync)
                if reached_synced_post:
                    logger.info(
                        f"Incremental sync: reached previously synced content at {total_fetched} posts",
                        extra={"user_id": user_id, "job_id": import_job_id},
                    )
                    break

                # Update progress
                elapsed_time = time.time() - start_time
                estimated_remaining = (
                    int((elapsed_time / total_fetched) * (import_job.total_items - total_fetched))
                    if total_fetched > 0
                    else None
                )

                import_job.update_progress(total_fetched, estimated_remaining)
                import_job.failed_items = total_failed
                import_job.save(update_fields=["failed_items"])

                # Update cursor
                after_cursor = batch_data["after"]
                has_more = batch_data["has_more"]

                logger.info(
                    f"Batch {batch_count}: {saved} saved, {failed} failed. "
                    f"Total: {total_saved}/{total_fetched}",
                    extra={"user_id": user_id, "job_id": import_job_id},
                )

            except RedditAPIError as e:
                error_msg = f"Reddit API error on batch {batch_count}: {str(e)}"
                logger.error(error_msg, exc_info=True, extra={"user_id": user_id})
                # Don't fail the whole job, just log and continue
                total_failed += 1
                break

            except Exception as e:
                error_msg = f"Unexpected error on batch {batch_count}: {str(e)}"
                logger.error(error_msg, exc_info=True, extra={"user_id": user_id})
                total_failed += 1
                break

        # Mark job as completed
        import_job.mark_completed()

        # Update user's subscription posts count
        user.subscription.increment_posts_count(count=total_saved)

        # Update sync tracking fields on user (for incremental sync)
        # IMPORTANT: Always update timestamp for incremental syncs, even if no new posts
        # This ensures the timestamp-based fallback works correctly on subsequent syncs
        if incremental or total_saved > 0:
            if total_saved > 0:
                # Get the most recent post to track for next sync
                most_recent_post = SavedPost.objects.filter(user=user).order_by('-reddit_created_at').first()
                if most_recent_post:
                    user.last_synced_reddit_post_id = most_recent_post.reddit_post_id
                    user.last_import_completed_at = timezone.now()
                    user.save(update_fields=['last_synced_reddit_post_id', 'last_import_completed_at'])
                    logger.info(
                        f"Updated sync tracking for user {user.username}: last_post_id={most_recent_post.reddit_post_id}",
                        extra={"user_id": user_id},
                    )
            else:
                # No new posts found, but still update timestamp for incremental sync
                # This prevents the timestamp-based fallback from breaking
                user.last_import_completed_at = timezone.now()
                user.save(update_fields=['last_import_completed_at'])
                logger.info(
                    f"Updated sync timestamp for user {user.username} (no new posts)",
                    extra={"user_id": user_id},
                )

        elapsed = time.time() - start_time
        logger.info(
            f"Import completed for user {user.username}: "
            f"{total_saved} saved, {total_failed} failed in {elapsed:.2f}s",
            extra={
                "user_id": user_id,
                "job_id": import_job_id,
                "total_saved": total_saved,
                "total_failed": total_failed,
                "duration_seconds": elapsed,
                "incremental": incremental,
            },
        )

        return {
            "success": True,
            "total_fetched": total_fetched,
            "total_saved": total_saved,
            "total_failed": total_failed,
            "duration_seconds": elapsed,
        }

    except ImportJob.DoesNotExist:
        error_msg = f"ImportJob {import_job_id} not found"
        logger.error(error_msg, extra={"job_id": import_job_id})
        return {"success": False, "error": error_msg}

    except User.DoesNotExist:
        error_msg = f"User {user_id} not found"
        logger.error(error_msg, extra={"user_id": user_id})
        try:
            import_job = ImportJob.objects.get(id=import_job_id)
            import_job.mark_failed(error_msg)
        except ImportJob.DoesNotExist:
            pass
        return {"success": False, "error": error_msg}

    except Exception as e:
        error_msg = f"Unexpected error: {str(e)}"
        logger.error(
            error_msg,
            exc_info=True,
            extra={"user_id": user_id, "job_id": import_job_id},
        )
        try:
            import_job = ImportJob.objects.get(id=import_job_id)
            import_job.mark_failed(error_msg)
        except ImportJob.DoesNotExist:
            pass

        # Retry if not max retries
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=60 * (2**self.request.retries))

        return {"success": False, "error": error_msg}


def _process_batch(user, posts_data: list, import_job: ImportJob, incremental: bool = False) -> tuple:
    """
    Process a batch of posts and save to database.

    Args:
        user: User instance
        posts_data: List of parsed post dictionaries
        import_job: ImportJob instance for tracking
        incremental: If True, stop when reaching previously synced content

    Returns:
        tuple: (saved_count, failed_count, should_stop)
    """
    saved_count = 0
    failed_count = 0
    should_stop = False

    for post_data in posts_data:
        try:
            # Check for incremental sync stop conditions
            if incremental:
                # Stop if we've reached the last synced post (by ID)
                if user.last_synced_reddit_post_id and post_data["reddit_post_id"] == user.last_synced_reddit_post_id:
                    logger.info(
                        f"Incremental sync: reached last synced post ID {user.last_synced_reddit_post_id}",
                        extra={"user_id": user.id},
                    )
                    should_stop = True
                    break

                # Stop if we've reached posts older than last import (time-based fallback)
                if user.last_import_completed_at and post_data["reddit_created_at"] < user.last_import_completed_at:
                    logger.info(
                        f"Incremental sync: reached posts older than last import ({user.last_import_completed_at})",
                        extra={"user_id": user.id},
                    )
                    should_stop = True
                    break

            # Check subscription limit for each post
            if not user.subscription.can_import_more_posts(count=1):
                logger.info(
                    f"Subscription limit reached for user {user.username}",
                    extra={"user_id": user.id, "tier": user.subscription.tier},
                )
                break

            # Use update_or_create to handle duplicates
            with transaction.atomic():
                saved_post, created = SavedPost.objects.update_or_create(
                    reddit_post_id=post_data["reddit_post_id"],
                    defaults={
                        "user": user,
                        "title": post_data["title"],
                        "content": post_data["content"],
                        "author": post_data["author"],
                        "subreddit": post_data["subreddit"],
                        "post_type": post_data["post_type"],
                        "url": post_data["url"],
                        "thumbnail": post_data["thumbnail"],
                        "score": post_data["score"],
                        "num_comments": post_data["num_comments"],
                        "reddit_created_at": post_data["reddit_created_at"],
                    },
                )

                if created:
                    saved_count += 1
                    logger.debug(
                        f"Created new post: {post_data['title'][:50]}",
                        extra={"user_id": user.id, "post_id": saved_post.id},
                    )
                else:
                    logger.debug(
                        f"Updated existing post: {post_data['title'][:50]}",
                        extra={"user_id": user.id, "post_id": saved_post.id},
                    )

        except Exception as e:
            logger.warning(
                f"Failed to save post {post_data.get('reddit_post_id', 'unknown')}: {str(e)}",
                exc_info=True,
                extra={"user_id": user.id},
            )
            failed_count += 1
            continue

    return saved_count, failed_count, should_stop
