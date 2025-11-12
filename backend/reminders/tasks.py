import logging
from celery import shared_task
from django.utils import timezone
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings

from .models import Reminder

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def trigger_single_reminder(self, reminder_id):
    """
    Trigger a single reminder at its exact scheduled time.

    This task is scheduled with eta=reminder_date when the reminder is created.
    It provides precise timing instead of relying on periodic checks.

    Args:
        reminder_id: ID of the reminder to trigger
    """
    try:
        reminder = Reminder.objects.select_related("user", "post").get(
            id=reminder_id
        )

        # Check if reminder is already triggered or was deleted
        if reminder.is_triggered:
            logger.info(
                f"Reminder {reminder_id} already triggered, skipping",
                extra={"reminder_id": reminder_id},
            )
            return

        # Mark reminder as triggered
        reminder.mark_as_triggered()

        logger.info(
            f"Triggered reminder {reminder_id} for user {reminder.user.id}",
            extra={
                "reminder_id": reminder_id,
                "user_id": reminder.user.id,
                "post_id": reminder.post.id,
            },
        )

        # Send email if user has email notifications enabled
        if (
            reminder.user.notification_email
            and reminder.user.email_notifications_enabled
        ):
            send_reminder_email.delay(reminder_id)

    except Reminder.DoesNotExist:
        logger.warning(
            f"Reminder {reminder_id} not found (may have been deleted)",
            extra={"reminder_id": reminder_id},
        )
    except Exception as e:
        logger.error(
            f"Error triggering reminder {reminder_id}: {str(e)}",
            exc_info=True,
            extra={"reminder_id": reminder_id},
        )
        # Retry with exponential backoff
        raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))


@shared_task(bind=True, max_retries=3)
def send_reminder_email(self, reminder_id):
    """
    Send email notification for a triggered reminder.

    Args:
        reminder_id: ID of the reminder to send email for
    """
    try:
        reminder = Reminder.objects.select_related("user", "post").get(
            id=reminder_id
        )

        # Check if user has email configured
        if not reminder.user.notification_email:
            logger.warning(
                f"No email configured for user {reminder.user.id}",
                extra={"reminder_id": reminder_id, "user_id": reminder.user.id},
            )
            return

        if not reminder.user.email_notifications_enabled:
            logger.info(
                f"Email notifications disabled for user {reminder.user.id}",
                extra={"reminder_id": reminder_id, "user_id": reminder.user.id},
            )
            return

        # Check if email is verified
        if not reminder.user.email_verified:
            logger.warning(
                f"Email not verified for user {reminder.user.id}, skipping reminder email",
                extra={"reminder_id": reminder_id, "user_id": reminder.user.id, "email": reminder.user.notification_email},
            )
            return

        # Prepare email context
        context = {
            "username": reminder.user.username,
            "post_title": reminder.post.title,
            "post_subreddit": reminder.post.subreddit,
            "post_url": reminder.post.url,
            "custom_message": reminder.message,
            "dashboard_link": f"{settings.FRONTEND_URL}/dashboard",
            "settings_link": f"{settings.FRONTEND_URL}/settings",
        }

        # Render email templates
        subject = f"[Savvitic] Reminder: {reminder.post.title[:50]}"
        html_message = render_to_string(
            "reminders/email/reminder.html", context
        )
        plain_message = render_to_string(
            "reminders/email/reminder.txt", context
        )

        # Send email
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[reminder.user.notification_email],
            html_message=html_message,
            fail_silently=False,
        )

        # Mark email as sent
        reminder.mark_email_sent()

        logger.info(
            f"Sent reminder email for reminder {reminder_id} to {reminder.user.notification_email}",
            extra={
                "reminder_id": reminder_id,
                "user_id": reminder.user.id,
                "email": reminder.user.notification_email,
            },
        )

    except Reminder.DoesNotExist:
        logger.warning(
            f"Reminder {reminder_id} not found for email",
            extra={"reminder_id": reminder_id},
        )
    except Exception as e:
        logger.error(
            f"Error sending reminder email for {reminder_id}: {str(e)}",
            exc_info=True,
            extra={"reminder_id": reminder_id},
        )
        # Retry with exponential backoff (2min, 4min, 8min)
        raise self.retry(exc=e, countdown=120 * (2 ** self.request.retries))


@shared_task
def cleanup_missed_reminders():
    """
    Fallback task to catch any reminders that weren't triggered by their scheduled tasks.

    This runs periodically (every 15 minutes) as a safety net to ensure no reminders
    are missed due to system failures, restarts, or other issues.

    This is NOT the primary triggering mechanism - that's handled by trigger_single_reminder.
    """
    try:
        now = timezone.now()

        # Find reminders that should have been triggered but weren't
        missed_reminders = Reminder.objects.filter(
            is_triggered=False, reminder_date__lte=now
        ).select_related("user", "post")

        count = missed_reminders.count()

        if count > 0:
            logger.warning(
                f"Found {count} missed reminders, triggering them now",
                extra={"count": count},
            )

            for reminder in missed_reminders:
                # Trigger immediately
                trigger_single_reminder.delay(reminder.id)

        logger.info(
            f"Cleanup task completed, processed {count} missed reminders",
            extra={"count": count},
        )

    except Exception as e:
        logger.error(
            f"Error in cleanup_missed_reminders: {str(e)}",
            exc_info=True,
        )


def schedule_reminder(reminder):
    """
    Schedule a Celery task to trigger a reminder at its exact time.

    Called when a reminder is created or updated with a new date.

    Args:
        reminder: Reminder instance to schedule

    Returns:
        task_id: Celery task ID for tracking
    """
    try:
        # Schedule task to run at exact reminder_date
        result = trigger_single_reminder.apply_async(
            args=[reminder.id],
            eta=reminder.reminder_date,
            task_id=f"reminder_{reminder.id}_{reminder.reminder_date.timestamp()}",
        )

        logger.info(
            f"Scheduled reminder {reminder.id} for {reminder.reminder_date}",
            extra={
                "reminder_id": reminder.id,
                "task_id": result.id,
                "eta": reminder.reminder_date.isoformat(),
            },
        )

        return result.id

    except Exception as e:
        logger.error(
            f"Error scheduling reminder {reminder.id}: {str(e)}",
            exc_info=True,
            extra={"reminder_id": reminder.id},
        )
        raise


def revoke_reminder_task(reminder):
    """
    Revoke a scheduled reminder task.

    Called when a reminder is deleted or its date is changed.

    Args:
        reminder: Reminder instance whose task should be revoked
    """
    try:
        from celery import current_app

        # Generate task ID (same format as schedule_reminder)
        task_id = f"reminder_{reminder.id}_{reminder.reminder_date.timestamp()}"

        # Revoke the task (terminate=True kills it if already running)
        current_app.control.revoke(task_id, terminate=True)

        logger.info(
            f"Revoked task for reminder {reminder.id}",
            extra={"reminder_id": reminder.id, "task_id": task_id},
        )

    except Exception as e:
        logger.warning(
            f"Error revoking task for reminder {reminder.id}: {str(e)}",
            extra={"reminder_id": reminder.id},
        )
        # Don't raise - this is a cleanup operation
