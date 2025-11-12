"""
Tests for reminders models.
"""

import pytest
from django.utils import timezone
from datetime import timedelta
from reminders.models import Reminder


@pytest.mark.django_db
class TestReminderModel:
    """Tests for Reminder model"""

    def test_create_reminder(self, user, saved_post):
        """Test creating a reminder"""
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date,
            message="Check this post tomorrow"
        )

        assert reminder.id is not None
        assert reminder.user == user
        assert reminder.post == saved_post
        assert reminder.reminder_date == future_date
        assert reminder.message == "Check this post tomorrow"
        assert reminder.is_triggered is False
        assert reminder.is_read is False
        assert reminder.is_snoozed is False
        assert reminder.triggered_at is None
        assert reminder.read_at is None
        assert reminder.email_sent_at is None
        assert reminder.created_at is not None
        assert reminder.updated_at is not None

    def test_reminder_string_representation(self, user, saved_post):
        """Test reminder __str__ method"""
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date
        )
        # String representation includes username, post title, and date
        str_repr = str(reminder)
        assert user.username in str_repr
        assert saved_post.title[:20] in str_repr  # Check first 20 chars
        assert "Reminder for" in str_repr

    def test_mark_as_triggered(self, user, saved_post):
        """Test marking reminder as triggered"""
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date
        )

        # Initially not triggered
        assert reminder.is_triggered is False
        assert reminder.triggered_at is None

        # Mark as triggered
        reminder.mark_as_triggered()

        # Reload from database
        reminder.refresh_from_db()

        # Check it's now triggered with timestamp
        assert reminder.is_triggered is True
        assert reminder.triggered_at is not None
        assert reminder.triggered_at <= timezone.now()

    def test_mark_as_read(self, user, saved_post):
        """Test marking reminder as read"""
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date,
            is_triggered=True
        )

        # Initially not read
        assert reminder.is_read is False
        assert reminder.read_at is None

        # Mark as read
        reminder.mark_as_read()

        # Reload from database
        reminder.refresh_from_db()

        # Check it's now read with timestamp
        assert reminder.is_read is True
        assert reminder.read_at is not None
        assert reminder.read_at <= timezone.now()

    def test_mark_email_sent(self, user, saved_post):
        """Test marking email as sent"""
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date,
            is_triggered=True
        )

        # Initially email not sent
        assert reminder.email_sent_at is None

        # Mark email as sent
        reminder.mark_email_sent()

        # Reload from database
        reminder.refresh_from_db()

        # Check email sent timestamp
        assert reminder.email_sent_at is not None
        assert reminder.email_sent_at <= timezone.now()

    def test_reminder_ordering(self, user, saved_post):
        """Test that reminders are ordered by reminder_date descending"""
        date1 = timezone.now() + timedelta(days=1)
        date2 = timezone.now() + timedelta(days=2)
        date3 = timezone.now() + timedelta(days=3)

        # Create in random order
        reminder2 = Reminder.objects.create(
            user=user, post=saved_post, reminder_date=date2
        )
        reminder1 = Reminder.objects.create(
            user=user, post=saved_post, reminder_date=date1
        )
        reminder3 = Reminder.objects.create(
            user=user, post=saved_post, reminder_date=date3
        )

        # Query all reminders
        reminders = list(Reminder.objects.all())

        # Should be ordered by reminder_date descending (most recent first)
        assert reminders[0].id == reminder3.id
        assert reminders[1].id == reminder2.id
        assert reminders[2].id == reminder1.id

    def test_reminder_without_message(self, user, saved_post):
        """Test creating reminder without optional message"""
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date
        )

        assert reminder.message == ""
        assert reminder.id is not None

    def test_cascade_delete_user(self, user, saved_post):
        """Test that reminders are deleted when user is deleted"""
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date
        )

        reminder_id = reminder.id
        user.delete()

        # Reminder should be deleted
        assert not Reminder.objects.filter(id=reminder_id).exists()

    def test_cascade_delete_post(self, user, saved_post):
        """Test that reminders are deleted when post is deleted"""
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date
        )

        reminder_id = reminder.id
        saved_post.delete()

        # Reminder should be deleted
        assert not Reminder.objects.filter(id=reminder_id).exists()
