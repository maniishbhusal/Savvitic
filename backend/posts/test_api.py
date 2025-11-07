"""
Tests for posts API endpoints.
"""

import pytest
from django.utils import timezone
from unittest.mock import patch, Mock
from rest_framework import status

from posts.models import SavedPost, ImportJob


@pytest.mark.django_db
class TestPostsListView:
    """Tests for GET /api/posts/"""

    def test_list_posts_authenticated(self, authenticated_client, user):
        """Test listing posts for authenticated user"""
        # Create test posts
        for i in range(5):
            SavedPost.objects.create(
                user=user,
                reddit_post_id=f"t3_test{i}",
                title=f"Test Post {i}",
                content=f"Content {i}",
                author="test_author",
                subreddit="python",
                post_type="text",
                reddit_created_at=timezone.now(),
            )

        response = authenticated_client.get("/api/posts/")

        assert response.status_code == status.HTTP_200_OK
        assert "results" in response.data
        assert response.data["count"] == 5
        assert len(response.data["results"]) == 5

    def test_list_posts_excludes_deleted(self, authenticated_client, user):
        """Test that deleted posts are excluded from list"""
        # Create normal post
        SavedPost.objects.create(
            user=user,
            reddit_post_id="t3_normal",
            title="Normal Post",
            content="",
            author="author",
            subreddit="test",
            post_type="text",
            reddit_created_at=timezone.now(),
        )

        # Create deleted post
        deleted_post = SavedPost.objects.create(
            user=user,
            reddit_post_id="t3_deleted",
            title="Deleted Post",
            content="",
            author="author",
            subreddit="test",
            post_type="text",
            reddit_created_at=timezone.now(),
        )
        deleted_post.soft_delete()

        response = authenticated_client.get("/api/posts/")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 1

    def test_list_posts_filter_by_subreddit(self, authenticated_client, user):
        """Test filtering posts by subreddit"""
        SavedPost.objects.create(
            user=user,
            reddit_post_id="t3_python",
            title="Python Post",
            content="",
            author="author",
            subreddit="python",
            post_type="text",
            reddit_created_at=timezone.now(),
        )

        SavedPost.objects.create(
            user=user,
            reddit_post_id="t3_django",
            title="Django Post",
            content="",
            author="author",
            subreddit="django",
            post_type="text",
            reddit_created_at=timezone.now(),
        )

        response = authenticated_client.get("/api/posts/?subreddit=python")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 1
        assert response.data["results"][0]["subreddit"] == "python"

    def test_list_posts_filter_by_post_type(self, authenticated_client, user):
        """Test filtering posts by type"""
        SavedPost.objects.create(
            user=user,
            reddit_post_id="t3_text",
            title="Text Post",
            content="",
            author="author",
            subreddit="test",
            post_type="text",
            reddit_created_at=timezone.now(),
        )

        SavedPost.objects.create(
            user=user,
            reddit_post_id="t3_link",
            title="Link Post",
            content="",
            author="author",
            subreddit="test",
            post_type="link",
            url="https://example.com",
            reddit_created_at=timezone.now(),
        )

        response = authenticated_client.get("/api/posts/?post_type=text")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 1
        assert response.data["results"][0]["post_type"] == "text"

    def test_list_posts_search(self, authenticated_client, user):
        """Test searching posts by title/content"""
        SavedPost.objects.create(
            user=user,
            reddit_post_id="t3_search1",
            title="Python Tutorial",
            content="Learn Python programming",
            author="author",
            subreddit="test",
            post_type="text",
            reddit_created_at=timezone.now(),
        )

        SavedPost.objects.create(
            user=user,
            reddit_post_id="t3_search2",
            title="Django Guide",
            content="Build web apps",
            author="author",
            subreddit="test",
            post_type="text",
            reddit_created_at=timezone.now(),
        )

        response = authenticated_client.get("/api/posts/?search=python")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 1

    def test_list_posts_pagination(self, authenticated_client, user):
        """Test pagination works correctly"""
        # Create 25 posts
        for i in range(25):
            SavedPost.objects.create(
                user=user,
                reddit_post_id=f"t3_page{i}",
                title=f"Post {i}",
                content="",
                author="author",
                subreddit="test",
                post_type="text",
                reddit_created_at=timezone.now(),
            )

        response = authenticated_client.get("/api/posts/")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 25
        # Default page size is 20
        assert len(response.data["results"]) == 20
        assert response.data["next"] is not None

    def test_list_posts_unauthenticated(self, api_client):
        """Test that unauthenticated requests are rejected"""
        response = api_client.get("/api/posts/")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestPostDetailView:
    """Tests for GET/PATCH/DELETE /api/posts/{id}/"""

    def test_get_post_detail(self, authenticated_client, user):
        """Test getting post details"""
        post = SavedPost.objects.create(
            user=user,
            reddit_post_id="t3_detail",
            title="Detail Post",
            content="Full content here",
            author="author",
            subreddit="test",
            post_type="text",
            notes="My notes",
            reddit_created_at=timezone.now(),
        )

        response = authenticated_client.get(f"/api/posts/{post.id}/")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["title"] == "Detail Post"
        assert response.data["content"] == "Full content here"
        assert response.data["notes"] == "My notes"

    def test_get_post_detail_not_found(self, authenticated_client):
        """Test getting non-existent post"""
        response = authenticated_client.get("/api/posts/99999/")

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_update_post_notes(self, authenticated_client, user):
        """Test updating post notes"""
        post = SavedPost.objects.create(
            user=user,
            reddit_post_id="t3_notes",
            title="Post",
            content="",
            author="author",
            subreddit="test",
            post_type="text",
            notes="Old notes",
            reddit_created_at=timezone.now(),
        )

        response = authenticated_client.patch(
            f"/api/posts/{post.id}/", {"notes": "Updated notes"}, format="json"
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.data["notes"] == "Updated notes"

        post.refresh_from_db()
        assert post.notes == "Updated notes"

    def test_delete_post(self, authenticated_client, user):
        """Test soft deleting a post"""
        post = SavedPost.objects.create(
            user=user,
            reddit_post_id="t3_delete",
            title="To Delete",
            content="",
            author="author",
            subreddit="test",
            post_type="text",
            reddit_created_at=timezone.now(),
        )

        response = authenticated_client.delete(f"/api/posts/{post.id}/")

        assert response.status_code == status.HTTP_200_OK

        post.refresh_from_db()
        assert post.is_deleted is True
        assert post.deleted_at is not None

    def test_cannot_access_other_users_post(self, authenticated_client, user_with_reddit):
        """Test user cannot access another user's post"""
        # Create post for different user
        other_post = SavedPost.objects.create(
            user=user_with_reddit,
            reddit_post_id="t3_other",
            title="Other User Post",
            content="",
            author="author",
            subreddit="test",
            post_type="text",
            reddit_created_at=timezone.now(),
        )

        # authenticated_client is for 'user', not 'user_with_reddit'
        response = authenticated_client.get(f"/api/posts/{other_post.id}/")

        assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
class TestPostSearchView:
    """Tests for GET /api/posts/search/"""

    def test_search_posts(self, authenticated_client, user):
        """Test searching posts"""
        SavedPost.objects.create(
            user=user,
            reddit_post_id="t3_search1",
            title="Python Programming Tutorial",
            content="Learn Python basics",
            author="author",
            subreddit="python",
            post_type="text",
            reddit_created_at=timezone.now(),
        )

        SavedPost.objects.create(
            user=user,
            reddit_post_id="t3_search2",
            title="JavaScript Guide",
            content="Learn JavaScript",
            author="author",
            subreddit="javascript",
            post_type="text",
            reddit_created_at=timezone.now(),
        )

        response = authenticated_client.get("/api/posts/search/?q=python")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 1
        assert "Python" in response.data["results"][0]["title"]

    def test_search_posts_no_query(self, authenticated_client):
        """Test search without query parameter"""
        response = authenticated_client.get("/api/posts/search/")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "required" in response.data["error"].lower()

    def test_search_posts_with_filters(self, authenticated_client, user):
        """Test search with additional filters"""
        SavedPost.objects.create(
            user=user,
            reddit_post_id="t3_combo1",
            title="Python in Django",
            content="",
            author="author",
            subreddit="django",
            post_type="text",
            reddit_created_at=timezone.now(),
        )

        SavedPost.objects.create(
            user=user,
            reddit_post_id="t3_combo2",
            title="Python basics",
            content="",
            author="author",
            subreddit="python",
            post_type="text",
            reddit_created_at=timezone.now(),
        )

        response = authenticated_client.get("/api/posts/search/?q=python&subreddit=django")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 1
        assert response.data["results"][0]["subreddit"] == "django"


@pytest.mark.django_db
class TestImportPostsView:
    """Tests for POST /api/posts/import/"""

    @patch("posts.views.import_reddit_saves_task")
    def test_import_posts_success(self, mock_task, authenticated_reddit_client, user_with_reddit):
        """Test triggering import successfully"""
        mock_task.delay.return_value = Mock(id="task_123")

        response = authenticated_reddit_client.post("/api/posts/import/")

        assert response.status_code == status.HTTP_202_ACCEPTED
        assert "job_id" in response.data
        assert "task_id" in response.data

        # Verify import job created
        assert ImportJob.objects.filter(user=user_with_reddit).exists()

        # Verify task was triggered
        mock_task.delay.assert_called_once()

    def test_import_posts_no_reddit_auth(self, authenticated_client):
        """Test import fails without Reddit auth"""
        response = authenticated_client.post("/api/posts/import/")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "Reddit authentication" in response.data["error"]

    @patch("posts.views.import_reddit_saves_task")
    def test_import_posts_already_in_progress(
        self, mock_task, authenticated_reddit_client, user_with_reddit
    ):
        """Test import fails if already in progress"""
        # Create existing import job
        ImportJob.objects.create(
            user=user_with_reddit, status="IN_PROGRESS", total_items=0
        )

        response = authenticated_reddit_client.post("/api/posts/import/")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "already in progress" in response.data["error"].lower()

        # Task should not be triggered
        mock_task.delay.assert_not_called()

    @patch("posts.views.import_reddit_saves_task")
    def test_import_posts_limit_check(
        self, mock_task, authenticated_reddit_client, user_with_reddit
    ):
        """Test import checks subscription limit"""
        # Set user to limit
        subscription = user_with_reddit.subscription
        subscription.tier = "FREE"
        subscription.posts_limit = 100
        subscription.posts_count = 100
        subscription.save()

        response = authenticated_reddit_client.post("/api/posts/import/")

        # Should be rejected by @require_posts_limit decorator
        assert response.status_code == status.HTTP_402_PAYMENT_REQUIRED

        # Task should not be triggered
        mock_task.delay.assert_not_called()


@pytest.mark.django_db
class TestImportStatusView:
    """Tests for GET /api/posts/import/status/"""

    def test_get_import_status(self, authenticated_reddit_client, user_with_reddit):
        """Test getting import job status"""
        job = ImportJob.objects.create(
            user=user_with_reddit,
            status="IN_PROGRESS",
            total_items=100,
            processed_items=50,
        )

        response = authenticated_reddit_client.get("/api/posts/import/status/")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["status"] == "IN_PROGRESS"
        assert response.data["progress_percentage"] == 50

    def test_get_import_status_no_jobs(self, authenticated_client):
        """Test status when no import jobs exist"""
        response = authenticated_client.get("/api/posts/import/status/")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["job"] is None

    def test_get_latest_import_status(self, authenticated_reddit_client, user_with_reddit):
        """Test getting status returns latest job"""
        import time

        # Create older job
        old_job = ImportJob.objects.create(
            user=user_with_reddit, status="COMPLETED", total_items=50
        )

        # Small delay to ensure different created_at timestamps
        time.sleep(0.01)

        # Create newer job
        new_job = ImportJob.objects.create(
            user=user_with_reddit, status="IN_PROGRESS", total_items=100
        )

        response = authenticated_reddit_client.get("/api/posts/import/status/")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["id"] == new_job.id
