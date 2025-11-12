"""
Tests for reminders API endpoints.
"""

import pytest
from django.utils import timezone
from datetime import timedelta
from django.urls import reverse
from reminders.models import Reminder


@pytest.mark.django_db
class TestReminderListCreateView:
    """Tests for GET /api/reminders/ and POST /api/reminders/"""

    def test_list_reminders_requires_authentication(self, api_client):
        """Test that listing reminders requires authentication"""
        url = reverse("reminder-list-create")
        response = api_client.get(url)
        assert response.status_code == 401

    def test_list_reminders_empty(self, authenticated_client):
        """Test listing reminders when none exist"""
        url = reverse("reminder-list-create")
        response = authenticated_client.get(url)
        assert response.status_code == 200
        assert response.data["count"] == 0
        assert response.data["results"] == []

    def test_list_reminders_success(self, authenticated_client, user, saved_post):
        """Test successfully listing reminders"""
        # Create reminders
        future_date1 = timezone.now() + timedelta(days=1)
        future_date2 = timezone.now() + timedelta(days=2)

        reminder1 = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date1,
            message="First reminder"
        )
        reminder2 = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date2,
            message="Second reminder"
        )

        url = reverse("reminder-list-create")
        response = authenticated_client.get(url)

        assert response.status_code == 200
        assert response.data["count"] == 2
        assert len(response.data["results"]) == 2
        assert response.data["limit"] == 20
        assert response.data["offset"] == 0

    def test_list_reminders_filter_upcoming(self, authenticated_client, user, saved_post):
        """Test filtering upcoming reminders"""
        # Create upcoming reminder
        future_date = timezone.now() + timedelta(days=1)
        upcoming = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date,
            is_triggered=False
        )

        # Create triggered reminder
        triggered = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=timezone.now() - timedelta(days=1),
            is_triggered=True
        )

        url = reverse("reminder-list-create")
        response = authenticated_client.get(url, {"filter": "upcoming"})

        assert response.status_code == 200
        assert response.data["count"] == 1
        assert response.data["results"][0]["id"] == upcoming.id

    def test_list_reminders_filter_triggered(self, authenticated_client, user, saved_post):
        """Test filtering triggered reminders"""
        # Create upcoming reminder
        upcoming = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=timezone.now() + timedelta(days=1),
            is_triggered=False
        )

        # Create triggered reminder
        triggered = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=timezone.now() - timedelta(days=1),
            is_triggered=True
        )

        url = reverse("reminder-list-create")
        response = authenticated_client.get(url, {"filter": "triggered"})

        assert response.status_code == 200
        assert response.data["count"] == 1
        assert response.data["results"][0]["id"] == triggered.id

    def test_list_reminders_pagination(self, authenticated_client, user, saved_post):
        """Test reminders pagination"""
        # Create 25 reminders
        for i in range(25):
            Reminder.objects.create(
                user=user,
                post=saved_post,
                reminder_date=timezone.now() + timedelta(days=i+1)
            )

        url = reverse("reminder-list-create")

        # First page (default limit=20)
        response = authenticated_client.get(url)
        assert response.status_code == 200
        assert response.data["count"] == 25
        assert len(response.data["results"]) == 20

        # Second page
        response = authenticated_client.get(url, {"offset": 20})
        assert response.status_code == 200
        assert len(response.data["results"]) == 5

    def test_list_reminders_only_user_reminders(self, authenticated_client, user, saved_post, db):
        """Test that users only see their own reminders"""
        from django.contrib.auth import get_user_model
        User = get_user_model()

        # Create another user
        other_user = User.objects.create_user(
            username="otheruser",
            email="other@example.com",
            password="testpass123"
        )

        # Create reminder for authenticated user
        my_reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=timezone.now() + timedelta(days=1)
        )

        # Create reminder for other user
        from posts.models import SavedPost
        other_post = SavedPost.objects.create(
            user=other_user,
            reddit_post_id="other_post_123",
            title="Other Post",
            author="other_author",
            subreddit="other_sub",
            post_type="text",
            url="https://reddit.com/r/other/comments/123",
            reddit_created_at=timezone.now()
        )
        other_reminder = Reminder.objects.create(
            user=other_user,
            post=other_post,
            reminder_date=timezone.now() + timedelta(days=1)
        )

        url = reverse("reminder-list-create")
        response = authenticated_client.get(url)

        assert response.status_code == 200
        assert response.data["count"] == 1
        assert response.data["results"][0]["id"] == my_reminder.id

    def test_create_reminder_requires_authentication(self, api_client):
        """Test that creating reminder requires authentication"""
        url = reverse("reminder-list-create")
        response = api_client.post(url, {})
        assert response.status_code == 401

    def test_create_reminder_success(self, authenticated_client, user, saved_post, mocker):
        """Test successfully creating a reminder"""
        # Mock the schedule_reminder function
        mock_schedule = mocker.patch("reminders.views.schedule_reminder")

        future_date = timezone.now() + timedelta(days=1)
        url = reverse("reminder-list-create")
        data = {
            "post": saved_post.id,
            "reminder_date": future_date.isoformat(),
            "message": "Check this later"
        }

        response = authenticated_client.post(url, data, format="json")

        assert response.status_code == 201
        assert response.data["post"]["id"] == saved_post.id
        assert response.data["message"] == "Check this later"
        assert response.data["is_triggered"] is False

        # Verify reminder was created
        reminder = Reminder.objects.get(id=response.data["id"])
        assert reminder.user == user
        assert reminder.post == saved_post

        # Verify schedule_reminder was called
        mock_schedule.assert_called_once()

        # Verify subscription count incremented
        user.subscription.refresh_from_db()
        assert user.subscription.reminders_count == 1

    def test_create_reminder_without_message(self, authenticated_client, saved_post, mocker):
        """Test creating reminder without optional message"""
        mock_schedule = mocker.patch("reminders.views.schedule_reminder")

        future_date = timezone.now() + timedelta(days=1)
        url = reverse("reminder-list-create")
        data = {
            "post": saved_post.id,
            "reminder_date": future_date.isoformat()
        }

        response = authenticated_client.post(url, data, format="json")

        assert response.status_code == 201
        assert response.data["message"] == ""

    def test_create_reminder_past_date_fails(self, authenticated_client, saved_post):
        """Test that creating reminder with past date fails"""
        past_date = timezone.now() - timedelta(days=1)
        url = reverse("reminder-list-create")
        data = {
            "post": saved_post.id,
            "reminder_date": past_date.isoformat()
        }

        response = authenticated_client.post(url, data, format="json")

        assert response.status_code == 400
        assert "reminder_date" in response.data

    def test_create_reminder_subscription_limit_free(self, authenticated_client, user, saved_post):
        """Test that FREE tier users cannot create more than 1 reminder"""
        # User has FREE subscription (auto-created)
        assert user.subscription.tier == "FREE"
        assert user.subscription.reminders_limit == 1

        # Create first reminder (should succeed)
        future_date = timezone.now() + timedelta(days=1)
        Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date
        )
        user.subscription.increment_reminders_count()

        # Try to create second reminder (should fail)
        url = reverse("reminder-list-create")
        data = {
            "post": saved_post.id,
            "reminder_date": (timezone.now() + timedelta(days=2)).isoformat()
        }

        response = authenticated_client.post(url, data, format="json")

        assert response.status_code == 402
        assert "error" in response.data
        assert "code" in response.data
        assert response.data["code"] == "LIMIT_EXCEEDED"

    def test_create_reminder_invalid_post(self, authenticated_client):
        """Test creating reminder with invalid post ID"""
        future_date = timezone.now() + timedelta(days=1)
        url = reverse("reminder-list-create")
        data = {
            "post": 99999,  # Non-existent post
            "reminder_date": future_date.isoformat()
        }

        response = authenticated_client.post(url, data, format="json")

        assert response.status_code == 400


@pytest.mark.django_db
class TestReminderDetailView:
    """Tests for GET/PATCH/DELETE /api/reminders/{id}/"""

    def test_get_reminder_requires_authentication(self, api_client):
        """Test that getting reminder requires authentication"""
        url = reverse("reminder-detail", kwargs={"reminder_id": 1})
        response = api_client.get(url)
        assert response.status_code == 401

    def test_get_reminder_success(self, authenticated_client, user, saved_post):
        """Test successfully getting a reminder"""
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date,
            message="Test message"
        )

        url = reverse("reminder-detail", kwargs={"reminder_id": reminder.id})
        response = authenticated_client.get(url)

        assert response.status_code == 200
        assert response.data["id"] == reminder.id
        assert response.data["message"] == "Test message"
        assert response.data["post"]["id"] == saved_post.id

    def test_get_reminder_not_found(self, authenticated_client):
        """Test getting non-existent reminder"""
        url = reverse("reminder-detail", kwargs={"reminder_id": 99999})
        response = authenticated_client.get(url)
        assert response.status_code == 404

    def test_get_reminder_other_user_forbidden(self, authenticated_client, saved_post, db):
        """Test that users cannot access other users' reminders"""
        from django.contrib.auth import get_user_model
        User = get_user_model()

        # Create another user
        other_user = User.objects.create_user(
            username="otheruser",
            email="other@example.com",
            password="testpass123"
        )

        # Create reminder for other user
        from posts.models import SavedPost
        other_post = SavedPost.objects.create(
            user=other_user,
            reddit_post_id="other_post_123",
            title="Other Post",
            author="other_author",
            subreddit="other_sub",
            post_type="text",
            url="https://reddit.com/r/other/comments/123",
            reddit_created_at=timezone.now()
        )
        other_reminder = Reminder.objects.create(
            user=other_user,
            post=other_post,
            reminder_date=timezone.now() + timedelta(days=1)
        )

        url = reverse("reminder-detail", kwargs={"reminder_id": other_reminder.id})
        response = authenticated_client.get(url)

        assert response.status_code == 404

    def test_update_reminder_message(self, authenticated_client, user, saved_post):
        """Test updating reminder message"""
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date,
            message="Original message"
        )

        url = reverse("reminder-detail", kwargs={"reminder_id": reminder.id})
        data = {"message": "Updated message"}

        response = authenticated_client.patch(url, data, format="json")

        assert response.status_code == 200
        assert response.data["message"] == "Updated message"

        # Verify in database
        reminder.refresh_from_db()
        assert reminder.message == "Updated message"

    def test_update_reminder_date_reschedules(self, authenticated_client, user, saved_post, mocker):
        """Test that updating reminder date reschedules the task"""
        mock_revoke = mocker.patch("reminders.views.revoke_reminder_task")
        mock_schedule = mocker.patch("reminders.views.schedule_reminder")

        old_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=old_date
        )

        new_date = timezone.now() + timedelta(days=2)
        url = reverse("reminder-detail", kwargs={"reminder_id": reminder.id})
        data = {"reminder_date": new_date.isoformat()}

        response = authenticated_client.patch(url, data, format="json")

        assert response.status_code == 200

        # Verify task was revoked and rescheduled
        mock_revoke.assert_called_once()
        mock_schedule.assert_called_once()

    def test_delete_reminder_success(self, authenticated_client, user, saved_post, mocker):
        """Test successfully deleting a reminder"""
        mock_revoke = mocker.patch("reminders.views.revoke_reminder_task")

        # Set up subscription
        user.subscription.reminders_count = 1
        user.subscription.save()

        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date
        )

        url = reverse("reminder-detail", kwargs={"reminder_id": reminder.id})
        response = authenticated_client.delete(url)

        assert response.status_code == 204

        # Verify reminder was deleted
        assert not Reminder.objects.filter(id=reminder.id).exists()

        # Verify task was revoked
        mock_revoke.assert_called_once()

        # Verify subscription count decremented
        user.subscription.refresh_from_db()
        assert user.subscription.reminders_count == 0


@pytest.mark.django_db
class TestMarkReminderReadView:
    """Tests for POST /api/reminders/{id}/mark-read/"""

    def test_mark_reminder_read_requires_authentication(self, api_client):
        """Test that marking reminder as read requires authentication"""
        url = reverse("mark-read", kwargs={"reminder_id": 1})
        response = api_client.post(url)
        assert response.status_code == 401

    def test_mark_reminder_read_success(self, authenticated_client, user, saved_post):
        """Test successfully marking reminder as read"""
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date,
            is_triggered=True
        )

        assert reminder.is_read is False
        assert reminder.read_at is None

        url = reverse("mark-read", kwargs={"reminder_id": reminder.id})
        response = authenticated_client.post(url)

        assert response.status_code == 200
        assert response.data["is_read"] is True
        assert response.data["read_at"] is not None

        # Verify in database
        reminder.refresh_from_db()
        assert reminder.is_read is True
        assert reminder.read_at is not None

    def test_mark_reminder_read_idempotent(self, authenticated_client, user, saved_post):
        """Test that marking reminder as read multiple times is idempotent"""
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date,
            is_triggered=True
        )

        url = reverse("mark-read", kwargs={"reminder_id": reminder.id})

        # Mark as read first time
        response1 = authenticated_client.post(url)
        assert response1.status_code == 200
        first_read_at = response1.data["read_at"]

        # Mark as read second time
        response2 = authenticated_client.post(url)
        assert response2.status_code == 200
        # Timestamp should remain the same
        assert response2.data["read_at"] == first_read_at


@pytest.mark.django_db
class TestUnreadCountView:
    """Tests for GET /api/reminders/unread-count/"""

    def test_unread_count_requires_authentication(self, api_client):
        """Test that getting unread count requires authentication"""
        url = reverse("unread-count")
        response = api_client.get(url)
        assert response.status_code == 401

    def test_unread_count_zero(self, authenticated_client):
        """Test unread count when no triggered reminders"""
        url = reverse("unread-count")
        response = authenticated_client.get(url)

        assert response.status_code == 200
        assert response.data["unread_count"] == 0

    def test_unread_count_with_triggered_reminders(self, authenticated_client, user, saved_post):
        """Test unread count with triggered unread reminders"""
        # Create triggered unread reminders
        for i in range(3):
            Reminder.objects.create(
                user=user,
                post=saved_post,
                reminder_date=timezone.now() + timedelta(days=i+1),
                is_triggered=True,
                is_read=False
            )

        # Create triggered read reminder
        Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=timezone.now() + timedelta(days=5),
            is_triggered=True,
            is_read=True
        )

        # Create untriggered reminder
        Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=timezone.now() + timedelta(days=6),
            is_triggered=False,
            is_read=False
        )

        url = reverse("unread-count")
        response = authenticated_client.get(url)

        assert response.status_code == 200
        assert response.data["unread_count"] == 3
