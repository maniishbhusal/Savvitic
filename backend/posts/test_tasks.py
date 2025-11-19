"""
Tests for Celery tasks.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from django.utils import timezone
from datetime import timedelta

from posts.tasks import import_reddit_saves_task, _process_batch
from posts.models import ImportJob, SavedPost


@pytest.mark.django_db
class TestImportRedditSavesTask:
    """Tests for import_reddit_saves_task"""

    @patch("posts.tasks.RedditAPIClient")
    @patch("posts.tasks.get_valid_reddit_token")
    def test_import_successful(
        self, mock_get_token, mock_reddit_client_class, user_with_reddit
    ):
        """Test successful import of Reddit saved posts"""
        # Setup
        mock_get_token.return_value = "valid_token"

        # Mock Reddit API client
        mock_client = Mock()
        mock_reddit_client_class.return_value = mock_client

        # Mock Reddit API responses
        mock_client.fetch_saved_posts.return_value = {
            "items": [
                {
                    "reddit_post_id": "t3_post1",
                    "title": "Test Post 1",
                    "content": "Content 1",
                    "author": "author1",
                    "subreddit": "test",
                    "post_type": "text",
                    "url": "https://reddit.com/post1",
                    "thumbnail": "",
                    "score": 10,
                    "num_comments": 5,
                    "reddit_created_at": timezone.now(),
                }
            ],
            "after": None,
            "has_more": False,
        }

        # Create import job
        import_job = ImportJob.objects.create(
            user=user_with_reddit, status="PENDING", total_items=0
        )

        # Execute task
        result = import_reddit_saves_task(user_with_reddit.id, import_job.id)

        # Verify results
        assert result["success"] is True
        assert result["total_saved"] == 1
        assert result["total_failed"] == 0

        # Verify import job updated
        import_job.refresh_from_db()
        assert import_job.status == "COMPLETED"
        assert import_job.total_items == 1

        # Verify post created
        assert SavedPost.objects.filter(user=user_with_reddit).count() == 1
        post = SavedPost.objects.first()
        assert post.title == "Test Post 1"

        # Verify subscription count updated
        user_with_reddit.subscription.refresh_from_db()
        assert user_with_reddit.subscription.posts_count == 1

    @patch("posts.tasks.RedditAPIClient")
    @patch("posts.tasks.get_valid_reddit_token")
    def test_import_multiple_batches(
        self, mock_get_token, mock_reddit_client_class, user_with_reddit
    ):
        """Test import with multiple batches/pagination"""
        mock_get_token.return_value = "valid_token"

        # Upgrade to PREMIUM to avoid subscription limit checks during batch processing
        subscription = user_with_reddit.subscription
        subscription.tier = "PREMIUM"
        subscription.posts_limit = -1  # Unlimited
        subscription.save()

        mock_client = Mock()
        mock_reddit_client_class.return_value = mock_client

        # First batch
        batch1 = {
            "items": [
                {
                    "reddit_post_id": "t3_batch1_post1",
                    "title": "Batch 1 Post 1",
                    "content": "",
                    "author": "author1",
                    "subreddit": "test",
                    "post_type": "text",
                    "url": "",
                    "thumbnail": "",
                    "score": 10,
                    "num_comments": 5,
                    "reddit_created_at": timezone.now(),
                }
            ],
            "after": "t3_cursor1",
            "has_more": True,
        }

        # Second batch
        batch2 = {
            "items": [
                {
                    "reddit_post_id": "t3_batch2_post1",
                    "title": "Batch 2 Post 1",
                    "content": "",
                    "author": "author2",
                    "subreddit": "test",
                    "post_type": "text",
                    "url": "",
                    "thumbnail": "",
                    "score": 20,
                    "num_comments": 10,
                    "reddit_created_at": timezone.now(),
                }
            ],
            "after": None,
            "has_more": False,
        }

        mock_client.fetch_saved_posts.side_effect = [batch1, batch2]

        import_job = ImportJob.objects.create(
            user=user_with_reddit, status="PENDING", total_items=0
        )

        result = import_reddit_saves_task(user_with_reddit.id, import_job.id)

        assert result["success"] is True
        assert result["total_saved"] == 2
        assert SavedPost.objects.filter(user=user_with_reddit).count() == 2

    @patch("posts.tasks.get_valid_reddit_token")
    def test_import_no_reddit_auth(self, mock_get_token, user):
        """Test import fails when user doesn't have Reddit auth"""
        mock_get_token.side_effect = ValueError("User doesn't have Reddit authentication")

        import_job = ImportJob.objects.create(
            user=user, status="PENDING", total_items=0
        )

        result = import_reddit_saves_task(user.id, import_job.id)

        assert result["success"] is False
        assert "Reddit authentication error" in result["error"]

        import_job.refresh_from_db()
        assert import_job.status == "FAILED"

    @patch("posts.tasks.RedditAPIClient")
    @patch("posts.tasks.get_valid_reddit_token")
    def test_import_stops_at_subscription_limit(
        self, mock_get_token, mock_reddit_client_class, user_with_reddit
    ):
        """Test import stops when subscription limit is reached"""
        mock_get_token.return_value = "valid_token"

        # Set subscription to FREE tier (100 posts limit) at limit
        subscription = user_with_reddit.subscription
        subscription.tier = "FREE"
        subscription.posts_limit = 100
        subscription.save()

        # Create 100 actual posts in database to reach limit
        for i in range(100):
            SavedPost.objects.create(
                user=user_with_reddit,
                reddit_post_id=f"t3_existing_{i}",
                title=f"Existing Post {i}",
                content="",
                author="author",
                subreddit="test",
                post_type="text",
                url=f"https://reddit.com/r/test/{i}",
                reddit_created_at=timezone.now(),
            )

        mock_client = Mock()
        mock_reddit_client_class.return_value = mock_client

        # Return 1 post, but should not import any due to limit
        mock_client.fetch_saved_posts.return_value = {
            "items": [
                {
                    "reddit_post_id": "t3_post1",
                    "title": "Post 1",
                    "content": "",
                    "author": "author",
                    "subreddit": "test",
                    "post_type": "text",
                    "url": "",
                    "thumbnail": "",
                    "score": 10,
                    "num_comments": 5,
                    "reddit_created_at": timezone.now(),
                },
            ],
            "after": None,
            "has_more": False,
        }

        import_job = ImportJob.objects.create(
            user=user_with_reddit, status="PENDING", total_items=0
        )

        result = import_reddit_saves_task(user_with_reddit.id, import_job.id)

        assert result["success"] is True
        # Should not import any posts (already at limit)
        assert result["total_saved"] == 0
        assert SavedPost.objects.filter(user=user_with_reddit).count() == 100

    @patch("posts.tasks.RedditAPIClient")
    @patch("posts.tasks.get_valid_reddit_token")
    def test_import_handles_reddit_api_error(
        self, mock_get_token, mock_reddit_client_class, user_with_reddit
    ):
        """Test import handles Reddit API errors gracefully"""
        from posts.reddit_client import RedditAPIError

        mock_get_token.return_value = "valid_token"

        mock_client = Mock()
        mock_reddit_client_class.return_value = mock_client
        mock_client.fetch_saved_posts.side_effect = RedditAPIError("API Error")

        import_job = ImportJob.objects.create(
            user=user_with_reddit, status="PENDING", total_items=0
        )

        result = import_reddit_saves_task(user_with_reddit.id, import_job.id)

        assert result["success"] is False
        assert "Reddit API error" in result["error"]

        import_job.refresh_from_db()
        assert import_job.status == "FAILED"

    def test_import_invalid_user(self):
        """Test import with non-existent user"""
        result = import_reddit_saves_task(99999, 99999)

        assert result["success"] is False
        assert "not found" in result["error"]

    def test_import_invalid_job(self, user_with_reddit):
        """Test import with non-existent job"""
        result = import_reddit_saves_task(user_with_reddit.id, 99999)

        assert result["success"] is False
        assert "not found" in result["error"]


@pytest.mark.django_db
class TestProcessBatch:
    """Tests for _process_batch helper function"""

    def test_process_batch_success(self, user_with_reddit):
        """Test processing a batch of posts"""
        import_job = ImportJob.objects.create(
            user=user_with_reddit, status="IN_PROGRESS", total_items=2
        )

        posts_data = [
            {
                "reddit_post_id": "t3_post1",
                "title": "Test Post 1",
                "content": "Content 1",
                "author": "author1",
                "subreddit": "test",
                "post_type": "text",
                "url": "",
                "thumbnail": "",
                "score": 10,
                "num_comments": 5,
                "reddit_created_at": timezone.now(),
            },
            {
                "reddit_post_id": "t3_post2",
                "title": "Test Post 2",
                "content": "Content 2",
                "author": "author2",
                "subreddit": "test",
                "post_type": "link",
                "url": "https://example.com",
                "thumbnail": "",
                "score": 20,
                "num_comments": 10,
                "reddit_created_at": timezone.now(),
            },
        ]

        saved, failed, should_stop = _process_batch(user_with_reddit, posts_data, import_job)

        assert saved == 2
        assert failed == 0
        assert should_stop is False
        assert SavedPost.objects.filter(user=user_with_reddit).count() == 2

    def test_process_batch_update_existing(self, user_with_reddit):
        """Test processing batch updates existing posts"""
        # Create existing post
        existing_post = SavedPost.objects.create(
            user=user_with_reddit,
            reddit_post_id="t3_existing",
            title="Old Title",
            content="Old Content",
            author="author",
            subreddit="test",
            post_type="text",
            score=10,
            num_comments=5,
            reddit_created_at=timezone.now() - timedelta(days=1),
        )

        import_job = ImportJob.objects.create(
            user=user_with_reddit, status="IN_PROGRESS", total_items=1
        )

        # Process batch with updated data for same post
        posts_data = [
            {
                "reddit_post_id": "t3_existing",
                "title": "Updated Title",
                "content": "Updated Content",
                "author": "author",
                "subreddit": "test",
                "post_type": "text",
                "url": "",
                "thumbnail": "",
                "score": 100,  # Updated score
                "num_comments": 50,  # Updated comments
                "reddit_created_at": timezone.now() - timedelta(days=1),
            }
        ]

        saved, failed, should_stop = _process_batch(user_with_reddit, posts_data, import_job)

        # Should update, not create new
        assert saved == 0  # Not newly created
        assert failed == 0
        assert should_stop is False
        assert SavedPost.objects.filter(user=user_with_reddit).count() == 1

        # Verify updates
        updated_post = SavedPost.objects.get(reddit_post_id="t3_existing")
        assert updated_post.title == "Updated Title"
        assert updated_post.score == 100

    def test_process_batch_handles_errors(self, user_with_reddit):
        """Test processing batch handles individual post errors"""
        import_job = ImportJob.objects.create(
            user=user_with_reddit, status="IN_PROGRESS", total_items=2
        )

        # One valid post, one with missing required field
        posts_data = [
            {
                "reddit_post_id": "t3_valid",
                "title": "Valid Post",
                "content": "",
                "author": "author",
                "subreddit": "test",
                "post_type": "text",
                "url": "",
                "thumbnail": "",
                "score": 10,
                "num_comments": 5,
                "reddit_created_at": timezone.now(),
            },
            {
                "reddit_post_id": "t3_invalid",
                # Missing title - will cause error
                "content": "",
                "author": "author",
                "subreddit": "test",
                "post_type": "text",
                "url": "",
                "thumbnail": "",
                "score": 10,
                "num_comments": 5,
                "reddit_created_at": timezone.now(),
            },
        ]

        saved, failed, should_stop = _process_batch(user_with_reddit, posts_data, import_job)

        # Should save valid post, fail on invalid
        assert saved == 1
        assert failed == 1
        assert should_stop is False
        assert SavedPost.objects.filter(user=user_with_reddit).count() == 1

    def test_process_batch_stops_at_limit(self, user_with_reddit):
        """Test batch processing stops when limit is reached"""
        # Set subscription at limit
        subscription = user_with_reddit.subscription
        subscription.tier = "FREE"
        subscription.posts_limit = 100
        subscription.save()

        # Create 100 actual posts in database to reach limit
        for i in range(100):
            SavedPost.objects.create(
                user=user_with_reddit,
                reddit_post_id=f"t3_existing_{i}",
                title=f"Existing Post {i}",
                content="",
                author="author",
                subreddit="test",
                post_type="text",
                url=f"https://reddit.com/r/test/{i}",
                reddit_created_at=timezone.now(),
            )

        import_job = ImportJob.objects.create(
            user=user_with_reddit, status="IN_PROGRESS", total_items=3
        )

        # Try to import 3 more posts
        posts_data = [
            {
                "reddit_post_id": f"t3_new_post{i}",
                "title": f"New Post {i}",
                "content": "",
                "author": "author",
                "subreddit": "test",
                "post_type": "text",
                "url": "",
                "thumbnail": "",
                "score": 10,
                "num_comments": 5,
                "reddit_created_at": timezone.now(),
            }
            for i in range(3)
        ]

        saved, failed, should_stop = _process_batch(user_with_reddit, posts_data, import_job)

        # Should not save any posts (already at limit)
        assert saved == 0
        assert should_stop is False
        assert SavedPost.objects.filter(user=user_with_reddit).count() == 100  # Still at limit


@pytest.mark.django_db
class TestIncrementalSync:
    """Test incremental sync functionality"""

    @patch("posts.tasks.RedditAPIClient")
    @patch("posts.tasks.get_valid_reddit_token")
    def test_incremental_sync_with_new_posts(
        self, mock_get_token, mock_reddit_client_class, user_with_reddit
    ):
        """Test incremental sync imports new posts since last sync"""
        mock_get_token.return_value = "valid_token"

        # Set up existing posts and sync state
        old_post_time = timezone.now() - timedelta(days=2)
        existing_post = SavedPost.objects.create(
            user=user_with_reddit,
            reddit_post_id="t3_old_post",
            title="Old Post",
            content="",
            author="author",
            subreddit="test",
            post_type="text",
            url="https://reddit.com/r/test/old",
            reddit_created_at=old_post_time,
        )

        # Set user's last sync state
        user_with_reddit.last_synced_reddit_post_id = "t3_old_post"
        user_with_reddit.last_import_completed_at = timezone.now() - timedelta(days=1)
        user_with_reddit.save()

        mock_client = Mock()
        mock_reddit_client_class.return_value = mock_client

        # Return new posts (should be imported)
        mock_client.fetch_saved_posts.return_value = {
            "items": [
                {
                    "reddit_post_id": "t3_new_post1",
                    "title": "New Post 1",
                    "content": "",
                    "author": "author",
                    "subreddit": "test",
                    "post_type": "text",
                    "url": "",
                    "thumbnail": "",
                    "score": 10,
                    "num_comments": 5,
                    "reddit_created_at": timezone.now(),
                },
                {
                    "reddit_post_id": "t3_old_post",  # Existing post
                    "title": "Old Post",
                    "content": "",
                    "author": "author",
                    "subreddit": "test",
                    "post_type": "text",
                    "url": "",
                    "thumbnail": "",
                    "score": 10,
                    "num_comments": 5,
                    "reddit_created_at": old_post_time,
                },
            ],
            "after": None,
            "has_more": False,
        }

        import_job = ImportJob.objects.create(
            user=user_with_reddit, status="PENDING", total_items=0
        )

        # Run incremental sync
        result = import_reddit_saves_task(
            user_with_reddit.id, import_job.id, incremental=True
        )

        assert result["success"] is True
        assert result["total_saved"] == 1  # Only new post
        assert SavedPost.objects.filter(user=user_with_reddit).count() == 2

        # Verify sync state updated
        user_with_reddit.refresh_from_db()
        assert user_with_reddit.last_synced_reddit_post_id == "t3_new_post1"
        assert user_with_reddit.last_import_completed_at is not None

    @patch("posts.tasks.RedditAPIClient")
    @patch("posts.tasks.get_valid_reddit_token")
    def test_incremental_sync_no_new_posts(
        self, mock_get_token, mock_reddit_client_class, user_with_reddit
    ):
        """Test incremental sync updates timestamp even when no new posts found"""
        mock_get_token.return_value = "valid_token"

        # Set up existing post
        existing_post = SavedPost.objects.create(
            user=user_with_reddit,
            reddit_post_id="t3_existing",
            title="Existing Post",
            content="",
            author="author",
            subreddit="test",
            post_type="text",
            url="https://reddit.com/r/test/existing",
            reddit_created_at=timezone.now() - timedelta(days=1),
        )

        # Set user's last sync state
        old_sync_time = timezone.now() - timedelta(hours=2)
        user_with_reddit.last_synced_reddit_post_id = "t3_existing"
        user_with_reddit.last_import_completed_at = old_sync_time
        user_with_reddit.save()

        mock_client = Mock()
        mock_reddit_client_class.return_value = mock_client

        # Return only existing posts (no new posts)
        mock_client.fetch_saved_posts.return_value = {
            "items": [
                {
                    "reddit_post_id": "t3_existing",
                    "title": "Existing Post",
                    "content": "",
                    "author": "author",
                    "subreddit": "test",
                    "post_type": "text",
                    "url": "",
                    "thumbnail": "",
                    "score": 10,
                    "num_comments": 5,
                    "reddit_created_at": timezone.now() - timedelta(days=1),
                },
            ],
            "after": None,
            "has_more": False,
        }

        import_job = ImportJob.objects.create(
            user=user_with_reddit, status="PENDING", total_items=0
        )

        # Run incremental sync
        result = import_reddit_saves_task(
            user_with_reddit.id, import_job.id, incremental=True
        )

        assert result["success"] is True
        assert result["total_saved"] == 0  # No new posts
        assert SavedPost.objects.filter(user=user_with_reddit).count() == 1

        # CRITICAL: Verify timestamp was updated despite no new posts
        user_with_reddit.refresh_from_db()
        assert user_with_reddit.last_import_completed_at > old_sync_time
        assert user_with_reddit.last_synced_reddit_post_id == "t3_existing"

    @patch("posts.tasks.RedditAPIClient")
    @patch("posts.tasks.get_valid_reddit_token")
    def test_incremental_sync_stops_at_synced_post_id(
        self, mock_get_token, mock_reddit_client_class, user_with_reddit
    ):
        """Test incremental sync stops when it reaches last synced post ID"""
        mock_get_token.return_value = "valid_token"

        # Upgrade to PREMIUM to avoid limit checks
        subscription = user_with_reddit.subscription
        subscription.tier = "PREMIUM"
        subscription.posts_limit = -1
        subscription.save()

        # Set up existing post
        existing_post = SavedPost.objects.create(
            user=user_with_reddit,
            reddit_post_id="t3_synced_post",
            title="Synced Post",
            content="",
            author="author",
            subreddit="test",
            post_type="text",
            url="https://reddit.com/r/test/synced",
            reddit_created_at=timezone.now() - timedelta(days=2),
        )

        # Set user's last sync state
        user_with_reddit.last_synced_reddit_post_id = "t3_synced_post"
        user_with_reddit.last_import_completed_at = timezone.now() - timedelta(days=1)
        user_with_reddit.save()

        mock_client = Mock()
        mock_reddit_client_class.return_value = mock_client

        # First batch has new posts
        batch1 = {
            "items": [
                {
                    "reddit_post_id": "t3_new1",
                    "title": "New Post 1",
                    "content": "",
                    "author": "author",
                    "subreddit": "test",
                    "post_type": "text",
                    "url": "",
                    "thumbnail": "",
                    "score": 10,
                    "num_comments": 5,
                    "reddit_created_at": timezone.now(),
                },
                {
                    "reddit_post_id": "t3_synced_post",  # Stop here
                    "title": "Synced Post",
                    "content": "",
                    "author": "author",
                    "subreddit": "test",
                    "post_type": "text",
                    "url": "",
                    "thumbnail": "",
                    "score": 10,
                    "num_comments": 5,
                    "reddit_created_at": timezone.now() - timedelta(days=2),
                },
            ],
            "after": "cursor1",
            "has_more": True,
        }

        # Second batch should NOT be fetched (stopped at synced post)
        batch2 = {
            "items": [
                {
                    "reddit_post_id": "t3_old",
                    "title": "Old Post",
                    "content": "",
                    "author": "author",
                    "subreddit": "test",
                    "post_type": "text",
                    "url": "",
                    "thumbnail": "",
                    "score": 10,
                    "num_comments": 5,
                    "reddit_created_at": timezone.now() - timedelta(days=3),
                },
            ],
            "after": None,
            "has_more": False,
        }

        mock_client.fetch_saved_posts.side_effect = [batch1, batch2]

        import_job = ImportJob.objects.create(
            user=user_with_reddit, status="PENDING", total_items=0
        )

        # Run incremental sync
        result = import_reddit_saves_task(
            user_with_reddit.id, import_job.id, incremental=True
        )

        assert result["success"] is True
        assert result["total_saved"] == 1  # Only t3_new1
        assert SavedPost.objects.filter(user=user_with_reddit).count() == 2

        # Verify second batch was NOT fetched (call_count should be 1)
        assert mock_client.fetch_saved_posts.call_count == 1

    @patch("posts.tasks.RedditAPIClient")
    @patch("posts.tasks.get_valid_reddit_token")
    def test_incremental_sync_stops_at_timestamp(
        self, mock_get_token, mock_reddit_client_class, user_with_reddit
    ):
        """Test incremental sync stops when posts are older than last sync timestamp"""
        mock_get_token.return_value = "valid_token"

        # Set up user's last sync timestamp (no post ID)
        last_sync_time = timezone.now() - timedelta(days=1)
        user_with_reddit.last_synced_reddit_post_id = None
        user_with_reddit.last_import_completed_at = last_sync_time
        user_with_reddit.save()

        mock_client = Mock()
        mock_reddit_client_class.return_value = mock_client

        # Return posts - some newer, some older than last sync
        mock_client.fetch_saved_posts.return_value = {
            "items": [
                {
                    "reddit_post_id": "t3_new",
                    "title": "New Post",
                    "content": "",
                    "author": "author",
                    "subreddit": "test",
                    "post_type": "text",
                    "url": "",
                    "thumbnail": "",
                    "score": 10,
                    "num_comments": 5,
                    "reddit_created_at": timezone.now(),  # Newer
                },
                {
                    "reddit_post_id": "t3_old",
                    "title": "Old Post",
                    "content": "",
                    "author": "author",
                    "subreddit": "test",
                    "post_type": "text",
                    "url": "",
                    "thumbnail": "",
                    "score": 10,
                    "num_comments": 5,
                    "reddit_created_at": timezone.now() - timedelta(days=2),  # Older
                },
            ],
            "after": None,
            "has_more": False,
        }

        import_job = ImportJob.objects.create(
            user=user_with_reddit, status="PENDING", total_items=0
        )

        # Run incremental sync
        result = import_reddit_saves_task(
            user_with_reddit.id, import_job.id, incremental=True
        )

        assert result["success"] is True
        assert result["total_saved"] == 1  # Only new post
        assert SavedPost.objects.filter(reddit_post_id="t3_new").exists()
        assert not SavedPost.objects.filter(reddit_post_id="t3_old").exists()

    @patch("posts.tasks.RedditAPIClient")
    @patch("posts.tasks.get_valid_reddit_token")
    def test_incremental_sync_after_zero_new_posts_sync(
        self, mock_get_token, mock_reddit_client_class, user_with_reddit
    ):
        """Test that incremental sync works correctly after a sync that found 0 new posts"""
        mock_get_token.return_value = "valid_token"

        # First sync: No new posts
        existing_post = SavedPost.objects.create(
            user=user_with_reddit,
            reddit_post_id="t3_existing",
            title="Existing Post",
            content="",
            author="author",
            subreddit="test",
            post_type="text",
            url="https://reddit.com/r/test/existing",
            reddit_created_at=timezone.now() - timedelta(days=2),
        )

        user_with_reddit.last_synced_reddit_post_id = "t3_existing"
        first_sync_time = timezone.now() - timedelta(hours=2)
        user_with_reddit.last_import_completed_at = first_sync_time
        user_with_reddit.save()

        mock_client = Mock()
        mock_reddit_client_class.return_value = mock_client

        # First incremental sync: Returns only existing post (0 new)
        mock_client.fetch_saved_posts.return_value = {
            "items": [
                {
                    "reddit_post_id": "t3_existing",
                    "title": "Existing Post",
                    "content": "",
                    "author": "author",
                    "subreddit": "test",
                    "post_type": "text",
                    "url": "",
                    "thumbnail": "",
                    "score": 10,
                    "num_comments": 5,
                    "reddit_created_at": timezone.now() - timedelta(days=2),
                },
            ],
            "after": None,
            "has_more": False,
        }

        import_job1 = ImportJob.objects.create(
            user=user_with_reddit, status="PENDING", total_items=0
        )

        result1 = import_reddit_saves_task(
            user_with_reddit.id, import_job1.id, incremental=True
        )

        assert result1["success"] is True
        assert result1["total_saved"] == 0

        # Verify timestamp was updated (THIS IS THE FIX!)
        user_with_reddit.refresh_from_db()
        second_sync_time = user_with_reddit.last_import_completed_at
        assert second_sync_time > first_sync_time

        # Second incremental sync: Now return a NEW post
        mock_client.fetch_saved_posts.return_value = {
            "items": [
                {
                    "reddit_post_id": "t3_brand_new",
                    "title": "Brand New Post",
                    "content": "",
                    "author": "author",
                    "subreddit": "test",
                    "post_type": "text",
                    "url": "",
                    "thumbnail": "",
                    "score": 10,
                    "num_comments": 5,
                    "reddit_created_at": timezone.now(),
                },
                {
                    "reddit_post_id": "t3_existing",
                    "title": "Existing Post",
                    "content": "",
                    "author": "author",
                    "subreddit": "test",
                    "post_type": "text",
                    "url": "",
                    "thumbnail": "",
                    "score": 10,
                    "num_comments": 5,
                    "reddit_created_at": timezone.now() - timedelta(days=2),
                },
            ],
            "after": None,
            "has_more": False,
        }

        import_job2 = ImportJob.objects.create(
            user=user_with_reddit, status="PENDING", total_items=0
        )

        result2 = import_reddit_saves_task(
            user_with_reddit.id, import_job2.id, incremental=True
        )

        # CRITICAL: Should import the new post because timestamp was updated correctly
        assert result2["success"] is True
        assert result2["total_saved"] == 1
        assert SavedPost.objects.filter(reddit_post_id="t3_brand_new").exists()
        assert SavedPost.objects.filter(user=user_with_reddit).count() == 2
