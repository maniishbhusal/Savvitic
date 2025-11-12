"""
Tests for reminders Celery tasks.
"""

import pytest
from django.utils import timezone
from datetime import timedelta
from unittest.mock import Mock, patch, MagicMock
from reminders.models import Reminder
from reminders.tasks import (
    trigger_single_reminder,
    send_reminder_email,
    cleanup_missed_reminders,
    schedule_reminder,
    revoke_reminder_task,
)


@pytest.mark.django_db
class TestTriggerSingleReminder:
    """Tests for trigger_single_reminder task"""

    def test_trigger_single_reminder_success(self, user, saved_post, mocker):
        """Test successfully triggering a reminder"""
        mock_send_email = mocker.patch("reminders.tasks.send_reminder_email.delay")

        # Create reminder
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date
        )

        assert reminder.is_triggered is False
        assert reminder.triggered_at is None

        # Trigger the reminder
        trigger_single_reminder(reminder.id)

        # Reload from database
        reminder.refresh_from_db()

        # Verify reminder was triggered
        assert reminder.is_triggered is True
        assert reminder.triggered_at is not None

        # Email should not be sent (user has no email configured)
        mock_send_email.assert_not_called()

    def test_trigger_reminder_sends_email_when_configured(self, user, saved_post, mocker):
        """Test that email is sent when user has email configured"""
        mock_send_email = mocker.patch("reminders.tasks.send_reminder_email.delay")

        # Configure user email
        user.notification_email = "user@example.com"
        user.email_notifications_enabled = True
        user.save()

        # Create reminder
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date
        )

        # Trigger the reminder
        trigger_single_reminder(reminder.id)

        # Verify email task was queued
        mock_send_email.assert_called_once_with(reminder.id)

    def test_trigger_reminder_no_email_when_disabled(self, user, saved_post, mocker):
        """Test that email is not sent when notifications disabled"""
        mock_send_email = mocker.patch("reminders.tasks.send_reminder_email.delay")

        # Configure user email but disable notifications
        user.notification_email = "user@example.com"
        user.email_notifications_enabled = False
        user.save()

        # Create reminder
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date
        )

        # Trigger the reminder
        trigger_single_reminder(reminder.id)

        # Email should not be sent
        mock_send_email.assert_not_called()

    def test_trigger_already_triggered_reminder_skips(self, user, saved_post, mocker):
        """Test that already triggered reminder is skipped"""
        mock_send_email = mocker.patch("reminders.tasks.send_reminder_email.delay")

        # Create already triggered reminder
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date,
            is_triggered=True,
            triggered_at=timezone.now()
        )

        original_triggered_at = reminder.triggered_at

        # Try to trigger again
        trigger_single_reminder(reminder.id)

        # Reload from database
        reminder.refresh_from_db()

        # Timestamp should not change
        assert reminder.triggered_at == original_triggered_at

        # Email should not be sent
        mock_send_email.assert_not_called()

    def test_trigger_nonexistent_reminder_handles_gracefully(self, mocker):
        """Test that triggering non-existent reminder doesn't crash"""
        # Should not raise exception
        trigger_single_reminder(99999)

    def test_trigger_reminder_with_deleted_post(self, user, saved_post):
        """Test triggering reminder where post was deleted"""
        # Create reminder
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date
        )

        reminder_id = reminder.id

        # Delete post (cascade deletes reminder)
        saved_post.delete()

        # Should handle gracefully (reminder no longer exists)
        trigger_single_reminder(reminder_id)


@pytest.mark.django_db
class TestSendReminderEmail:
    """Tests for send_reminder_email task"""

    def test_send_reminder_email_success(self, user, saved_post, mocker, settings):
        """Test successfully sending reminder email"""
        mock_send_mail = mocker.patch("reminders.tasks.send_mail")
        mock_render_html = mocker.patch("reminders.tasks.render_to_string")
        mock_render_html.return_value = "<html>Test email</html>"

        # Configure user email
        user.notification_email = "user@example.com"
        user.email_notifications_enabled = True
        user.save()

        # Create triggered reminder
        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date,
            is_triggered=True,
            message="Check this post"
        )

        assert reminder.email_sent_at is None

        # Send email
        send_reminder_email(reminder.id)

        # Verify email was sent
        mock_send_mail.assert_called_once()
        call_args = mock_send_mail.call_args

        # Check email parameters
        assert "Savvitic" in call_args.kwargs["subject"]
        assert reminder.post.title[:50] in call_args.kwargs["subject"]
        assert user.notification_email in call_args.kwargs["recipient_list"]
        assert call_args.kwargs["html_message"] is not None
        assert call_args.kwargs["fail_silently"] is False

        # Verify email_sent_at was updated
        reminder.refresh_from_db()
        assert reminder.email_sent_at is not None

    def test_send_email_includes_custom_message(self, user, saved_post, mocker):
        """Test that email includes custom message when provided"""
        mock_send_mail = mocker.patch("reminders.tasks.send_mail")
        mock_render_html = mocker.patch("reminders.tasks.render_to_string")
        mock_render_html.return_value = "<html>This is my custom note</html>"

        # Configure user email
        user.notification_email = "user@example.com"
        user.email_notifications_enabled = True
        user.save()

        # Create reminder with custom message
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=timezone.now() + timedelta(days=1),
            is_triggered=True,
            message="This is my custom note"
        )

        # Send email
        send_reminder_email(reminder.id)

        # Verify custom message is in email content
        call_args = mock_send_mail.call_args
        html_message = call_args.kwargs["html_message"]
        assert "This is my custom note" in html_message

    def test_send_email_no_email_configured(self, user, saved_post, mocker):
        """Test that email is not sent when user has no email configured"""
        mock_send_mail = mocker.patch("reminders.tasks.send_mail")

        # User has no email configured
        assert user.notification_email is None

        # Create reminder
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=timezone.now() + timedelta(days=1),
            is_triggered=True
        )

        # Try to send email
        send_reminder_email(reminder.id)

        # Email should not be sent
        mock_send_mail.assert_not_called()

    def test_send_email_notifications_disabled(self, user, saved_post, mocker):
        """Test that email is not sent when notifications disabled"""
        mock_send_mail = mocker.patch("reminders.tasks.send_mail")

        # Configure email but disable notifications
        user.notification_email = "user@example.com"
        user.email_notifications_enabled = False
        user.save()

        # Create reminder
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=timezone.now() + timedelta(days=1),
            is_triggered=True
        )

        # Try to send email
        send_reminder_email(reminder.id)

        # Email should not be sent
        mock_send_mail.assert_not_called()

    def test_send_email_nonexistent_reminder(self, mocker):
        """Test sending email for non-existent reminder"""
        mock_send_mail = mocker.patch("reminders.tasks.send_mail")

        # Should not raise exception
        send_reminder_email(99999)

        # Email should not be sent
        mock_send_mail.assert_not_called()


@pytest.mark.django_db
class TestCleanupMissedReminders:
    """Tests for cleanup_missed_reminders task"""

    def test_cleanup_no_missed_reminders(self, mocker):
        """Test cleanup when no reminders are missed"""
        mock_trigger = mocker.patch("reminders.tasks.trigger_single_reminder.delay")

        # Run cleanup
        cleanup_missed_reminders()

        # No reminders should be triggered
        mock_trigger.assert_not_called()

    def test_cleanup_triggers_missed_reminders(self, user, saved_post, mocker):
        """Test that cleanup triggers missed reminders"""
        mock_trigger = mocker.patch("reminders.tasks.trigger_single_reminder.delay")

        # Create past reminders that should have been triggered
        past_date1 = timezone.now() - timedelta(hours=2)
        past_date2 = timezone.now() - timedelta(hours=1)

        reminder1 = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=past_date1,
            is_triggered=False
        )
        reminder2 = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=past_date2,
            is_triggered=False
        )

        # Create future reminder (should not be triggered)
        future_date = timezone.now() + timedelta(days=1)
        future_reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date,
            is_triggered=False
        )

        # Run cleanup
        cleanup_missed_reminders()

        # Should trigger only the 2 past reminders
        assert mock_trigger.call_count == 2
        triggered_ids = [call[0][0] for call in mock_trigger.call_args_list]
        assert reminder1.id in triggered_ids
        assert reminder2.id in triggered_ids
        assert future_reminder.id not in triggered_ids

    def test_cleanup_skips_already_triggered(self, user, saved_post, mocker):
        """Test that cleanup skips already triggered reminders"""
        mock_trigger = mocker.patch("reminders.tasks.trigger_single_reminder.delay")

        # Create past reminder that's already triggered
        past_date = timezone.now() - timedelta(hours=1)
        triggered_reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=past_date,
            is_triggered=True,
            triggered_at=timezone.now()
        )

        # Run cleanup
        cleanup_missed_reminders()

        # Should not trigger
        mock_trigger.assert_not_called()


@pytest.mark.django_db
class TestScheduleReminder:
    """Tests for schedule_reminder helper function"""

    def test_schedule_reminder_success(self, user, saved_post, mocker):
        """Test successfully scheduling a reminder"""
        mock_apply_async = mocker.patch(
            "reminders.tasks.trigger_single_reminder.apply_async"
        )
        mock_result = Mock()
        mock_result.id = "task_123"
        mock_apply_async.return_value = mock_result

        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date
        )

        # Schedule reminder
        task_id = schedule_reminder(reminder)

        # Verify apply_async was called with correct parameters
        mock_apply_async.assert_called_once()
        call_kwargs = mock_apply_async.call_args.kwargs

        assert call_kwargs["args"] == [reminder.id]
        assert call_kwargs["eta"] == reminder.reminder_date
        assert f"reminder_{reminder.id}" in call_kwargs["task_id"]

        # Verify task ID was returned
        assert task_id == "task_123"

    def test_schedule_reminder_generates_unique_task_id(self, user, saved_post, mocker):
        """Test that task IDs are unique based on reminder and date"""
        mock_apply_async = mocker.patch(
            "reminders.tasks.trigger_single_reminder.apply_async"
        )
        mock_result = Mock()
        mock_result.id = "task_123"
        mock_apply_async.return_value = mock_result

        date1 = timezone.now() + timedelta(days=1)
        date2 = timezone.now() + timedelta(days=2)

        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=date1
        )

        # Schedule with first date
        schedule_reminder(reminder)
        task_id_1 = mock_apply_async.call_args.kwargs["task_id"]

        # Update date and schedule again
        reminder.reminder_date = date2
        reminder.save()
        schedule_reminder(reminder)
        task_id_2 = mock_apply_async.call_args.kwargs["task_id"]

        # Task IDs should be different
        assert task_id_1 != task_id_2


@pytest.mark.django_db
class TestRevokeReminderTask:
    """Tests for revoke_reminder_task helper function"""

    def test_revoke_reminder_task_success(self, user, saved_post, mocker):
        """Test successfully revoking a reminder task"""
        mock_revoke = mocker.patch("celery.app.control.Control.revoke")

        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date
        )

        # Revoke task
        revoke_reminder_task(reminder)

        # Verify revoke was called
        mock_revoke.assert_called_once()
        call_args = mock_revoke.call_args

        # Check task ID format
        task_id = call_args[0][0]
        assert f"reminder_{reminder.id}" in task_id

        # Check terminate flag
        assert call_args.kwargs["terminate"] is True

    def test_revoke_handles_errors_gracefully(self, user, saved_post, mocker):
        """Test that revoke handles errors without raising"""
        mock_revoke = mocker.patch(
            "celery.app.control.Control.revoke",
            side_effect=Exception("Revoke failed")
        )

        future_date = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=user,
            post=saved_post,
            reminder_date=future_date
        )

        # Should not raise exception
        revoke_reminder_task(reminder)
