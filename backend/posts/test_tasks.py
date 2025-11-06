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
        subscription.posts_count = 100  # Already at limit
        subscription.save()

        mock_client = Mock()
        mock_reddit_client_class.return_value = mock_client

        # Return 2 posts, but should not import any due to limit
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

        subscription.refresh_from_db()
        assert subscription.posts_count == 100  # Still at limit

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

        saved, failed = _process_batch(user_with_reddit, posts_data, import_job)

        assert saved == 2
        assert failed == 0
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

        saved, failed = _process_batch(user_with_reddit, posts_data, import_job)

        # Should update, not create new
        assert saved == 0  # Not newly created
        assert failed == 0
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

        saved, failed = _process_batch(user_with_reddit, posts_data, import_job)

        # Should save valid post, fail on invalid
        assert saved == 1
        assert failed == 1
        assert SavedPost.objects.filter(user=user_with_reddit).count() == 1

    def test_process_batch_stops_at_limit(self, user_with_reddit):
        """Test batch processing stops when limit is reached"""
        # Set subscription at limit
        subscription = user_with_reddit.subscription
        subscription.tier = "FREE"
        subscription.posts_limit = 100
        subscription.posts_count = 100  # Already at limit
        subscription.save()

        import_job = ImportJob.objects.create(
            user=user_with_reddit, status="IN_PROGRESS", total_items=3
        )

        # Try to import 3 posts
        posts_data = [
            {
                "reddit_post_id": f"t3_post{i}",
                "title": f"Post {i}",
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

        saved, failed = _process_batch(user_with_reddit, posts_data, import_job)

        # Should not save any posts (already at limit)
        assert saved == 0
        assert SavedPost.objects.filter(user=user_with_reddit).count() == 0
