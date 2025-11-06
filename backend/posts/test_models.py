"""
Tests for posts app models.
"""

import pytest
from django.utils import timezone
from datetime import timedelta
from posts.models import SavedPost, ImportJob


@pytest.mark.django_db
class TestSavedPostModel:
    """Tests for SavedPost model"""

    def test_create_saved_post(self, user_with_reddit):
        """Test creating a saved post"""
        post = SavedPost.objects.create(
            user=user_with_reddit,
            reddit_post_id="t3_abc123",
            title="Test Post Title",
            content="Test post content",
            author="test_author",
            subreddit="python",
            post_type="text",
            url="https://reddit.com/r/python/comments/abc123",
            score=100,
            num_comments=50,
            reddit_created_at=timezone.now(),
        )

        assert post.id is not None
        assert post.user == user_with_reddit
        assert post.reddit_post_id == "t3_abc123"
        assert post.title == "Test Post Title"
        assert post.is_deleted is False

    def test_saved_post_str(self, user_with_reddit):
        """Test __str__ method of SavedPost"""
        post = SavedPost.objects.create(
            user=user_with_reddit,
            reddit_post_id="t3_xyz789",
            title="A Very Long Title That Should Be Truncated After Fifty Characters For Display",
            content="Content",
            author="test_author",
            subreddit="test",
            reddit_created_at=timezone.now(),
        )

        str_repr = str(post)
        assert "test_author" in str_repr
        assert len(str_repr) <= 100  # Should be truncated

    def test_soft_delete_post(self, user_with_reddit):
        """Test soft deleting a post"""
        post = SavedPost.objects.create(
            user=user_with_reddit,
            reddit_post_id="t3_delete_me",
            title="To be deleted",
            content="Content",
            author="test_author",
            subreddit="test",
            reddit_created_at=timezone.now(),
        )

        assert post.is_deleted is False
        assert post.deleted_at is None

        post.soft_delete()

        assert post.is_deleted is True
        assert post.deleted_at is not None
        assert post.deleted_at <= timezone.now()

    def test_unique_reddit_post_id(self, user_with_reddit):
        """Test that reddit_post_id is unique"""
        SavedPost.objects.create(
            user=user_with_reddit,
            reddit_post_id="t3_unique123",
            title="First Post",
            content="Content",
            author="author1",
            subreddit="test",
            reddit_created_at=timezone.now(),
        )

        # Trying to create another post with same reddit_post_id should fail
        from django.db import IntegrityError

        with pytest.raises(IntegrityError):
            SavedPost.objects.create(
                user=user_with_reddit,
                reddit_post_id="t3_unique123",
                title="Duplicate Post",
                content="Content",
                author="author2",
                subreddit="test2",
                reddit_created_at=timezone.now(),
            )


@pytest.mark.django_db
class TestImportJobModel:
    """Tests for ImportJob model"""

    def test_create_import_job(self, user_with_reddit):
        """Test creating an import job"""
        job = ImportJob.objects.create(
            user=user_with_reddit, status="PENDING", total_items=0
        )

        assert job.id is not None
        assert job.user == user_with_reddit
        assert job.status == "PENDING"
        assert job.processed_items == 0
        assert job.failed_items == 0

    def test_import_job_progress_percentage(self, user_with_reddit):
        """Test progress percentage calculation"""
        job = ImportJob.objects.create(
            user=user_with_reddit,
            status="IN_PROGRESS",
            total_items=100,
            processed_items=0,
        )

        assert job.progress_percentage == 0

        job.processed_items = 50
        assert job.progress_percentage == 50

        job.processed_items = 100
        assert job.progress_percentage == 100

    def test_import_job_progress_percentage_zero_total(self, user_with_reddit):
        """Test progress percentage when total is zero"""
        job = ImportJob.objects.create(
            user=user_with_reddit, status="PENDING", total_items=0, processed_items=0
        )

        assert job.progress_percentage == 0

    def test_import_job_is_complete(self, user_with_reddit):
        """Test is_complete property"""
        job = ImportJob.objects.create(
            user=user_with_reddit, status="PENDING", total_items=100
        )

        assert job.is_complete is False

        job.status = "IN_PROGRESS"
        job.save()
        assert job.is_complete is False

        job.status = "COMPLETED"
        job.save()
        assert job.is_complete is True

        job.status = "FAILED"
        job.save()
        assert job.is_complete is True

    def test_mark_started(self, user_with_reddit):
        """Test marking job as started"""
        job = ImportJob.objects.create(
            user=user_with_reddit, status="PENDING", total_items=100
        )

        assert job.started_at is None
        assert job.status == "PENDING"

        job.mark_started()

        assert job.status == "IN_PROGRESS"
        assert job.started_at is not None
        assert job.started_at <= timezone.now()

    def test_mark_completed(self, user_with_reddit):
        """Test marking job as completed"""
        job = ImportJob.objects.create(
            user=user_with_reddit, status="IN_PROGRESS", total_items=100
        )

        assert job.completed_at is None

        job.mark_completed()

        assert job.status == "COMPLETED"
        assert job.completed_at is not None
        assert job.completed_at <= timezone.now()

    def test_mark_failed(self, user_with_reddit):
        """Test marking job as failed"""
        job = ImportJob.objects.create(
            user=user_with_reddit, status="IN_PROGRESS", total_items=100
        )

        error_msg = "Reddit API error"
        job.mark_failed(error_msg)

        assert job.status == "FAILED"
        assert job.error_message == error_msg
        assert job.completed_at is not None

    def test_update_progress(self, user_with_reddit):
        """Test updating job progress"""
        job = ImportJob.objects.create(
            user=user_with_reddit,
            status="IN_PROGRESS",
            total_items=200,
            processed_items=0,
        )

        job.update_progress(50, estimated_time=120)

        assert job.processed_items == 50
        assert job.estimated_time_remaining == 120

    def test_import_job_str(self, user_with_reddit):
        """Test __str__ method of ImportJob"""
        job = ImportJob.objects.create(
            user=user_with_reddit, status="PENDING", total_items=100
        )

        str_repr = str(job)
        assert str(job.id) in str_repr
        assert user_with_reddit.username in str_repr
        assert "PENDING" in str_repr
