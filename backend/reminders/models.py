from django.db import models
from django.conf import settings
from django.utils import timezone


class Reminder(models.Model):
    """
    Reminder model for scheduling notifications about saved Reddit posts.

    Features:
    - In-app notifications (is_triggered, is_read flags)
    - Optional email notifications (if user has verified email set)
    - Snooze functionality (future enhancement)
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reminders",
        help_text="User who created this reminder"
    )

    post = models.ForeignKey(
        "posts.SavedPost",
        on_delete=models.CASCADE,
        related_name="reminders",
        help_text="The saved post to remind about"
    )

    reminder_date = models.DateTimeField(
        help_text="When to trigger the reminder (must be in future)"
    )

    message = models.TextField(
        max_length=500,
        blank=True,
        help_text="Optional custom reminder message"
    )

    # Status tracking
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text="False when disabled due to subscription downgrade (FREE tier limit)"
    )

    is_triggered = models.BooleanField(
        default=False,
        db_index=True,
        help_text="True when reminder_date has passed (set by Celery task)"
    )

    is_read = models.BooleanField(
        default=False,
        help_text="True when user has viewed the notification"
    )

    is_snoozed = models.BooleanField(
        default=False,
        help_text="True if reminder has been snoozed (future enhancement)"
    )

    # Timestamps
    triggered_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the reminder was triggered"
    )

    read_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the user marked the reminder as read"
    )

    email_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When email notification was sent (if user has email enabled)"
    )

    celery_task_id = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Celery task ID for scheduled reminder (for revoking on update/delete)"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-reminder_date"]
        indexes = [
            models.Index(fields=["user", "reminder_date"]),
            models.Index(fields=["is_triggered", "reminder_date"]),
            models.Index(fields=["user", "is_triggered", "is_read"]),
        ]
        verbose_name = "Reminder"
        verbose_name_plural = "Reminders"

    def __str__(self):
        return f"Reminder for {self.user.username}: {self.post.title[:50]} on {self.reminder_date}"

    def mark_as_triggered(self):
        """Mark reminder as triggered (called by Celery task)"""
        self.is_triggered = True
        self.triggered_at = timezone.now()
        self.save(update_fields=["is_triggered", "triggered_at", "updated_at"])

    def mark_as_read(self):
        """Mark reminder as read (called when user views notification)"""
        self.is_read = True
        self.read_at = timezone.now()
        self.save(update_fields=["is_read", "read_at", "updated_at"])

    def mark_email_sent(self):
        """Mark email as sent (called after email delivery)"""
        self.email_sent_at = timezone.now()
        self.save(update_fields=["email_sent_at", "updated_at"])

    @property
    def is_upcoming(self):
        """True if reminder hasn't been triggered yet"""
        return not self.is_triggered

    @property
    def is_past_due(self):
        """True if reminder_date has passed but not yet triggered"""
        return timezone.now() >= self.reminder_date and not self.is_triggered
