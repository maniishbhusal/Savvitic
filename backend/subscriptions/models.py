"""
Subscription models for Savvitic.

Manages user subscription tiers (FREE/PREMIUM) and usage limits.
"""

import logging
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator

logger = logging.getLogger(__name__)


class UserSubscription(models.Model):
    """
    User subscription model managing tier limits and usage tracking.

    FREE tier: 100 posts, 1 reminder
    PREMIUM tier: Unlimited posts and reminders
    """

    TIER_CHOICES = [
        ('FREE', 'Free'),
        ('PREMIUM', 'Premium'),
    ]

    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('CANCELLED', 'Cancelled'),
        ('EXPIRED', 'Expired'),
        ('PAST_DUE', 'Past Due'),
    ]

    # User relationship
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='subscription'
    )

    # Tier and limits
    tier = models.CharField(
        max_length=10,
        choices=TIER_CHOICES,
        default='FREE'
    )
    posts_limit = models.IntegerField(
        default=100,
        validators=[MinValueValidator(0)],
        help_text="Maximum number of posts allowed (-1 for unlimited)"
    )
    reminders_limit = models.IntegerField(
        default=1,
        validators=[MinValueValidator(0)],
        help_text="Maximum number of active reminders allowed (-1 for unlimited)"
    )

    # Usage tracking
    posts_count = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Current number of posts imported"
    )
    reminders_count = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Current number of active reminders"
    )

    # DodoPayments integration
    dodo_customer_id = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="DodoPayments customer ID"
    )
    dodo_subscription_id = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="DodoPayments subscription ID"
    )
    subscription_status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='ACTIVE'
    )

    # Subscription period
    current_period_start = models.DateTimeField(blank=True, null=True)
    current_period_end = models.DateTimeField(blank=True, null=True)
    cancel_at_period_end = models.BooleanField(default=False)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'user_subscriptions'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['tier']),
            models.Index(fields=['subscription_status']),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.tier}"

    def can_import_more_posts(self, count=1):
        """
        Check if user can import more posts.

        Args:
            count: Number of posts to import (default: 1)

        Returns:
            bool: True if user has capacity, False otherwise
        """
        if self.tier == 'PREMIUM':
            return True

        if self.posts_limit == -1:
            return True

        # Count actual non-deleted posts in database (not the cached posts_count)
        # This ensures accurate limits even after downgrade with excess posts
        from posts.models import SavedPost
        actual_count = SavedPost.objects.filter(
            user=self.user,
            is_deleted=False
        ).count()

        # If already over limit (due to downgrade), block all new imports
        if actual_count >= self.posts_limit:
            return False

        return (actual_count + count) <= self.posts_limit

    def can_create_reminder(self):
        """
        Check if user can create more reminders.

        For FREE tier users, only counts ACTIVE reminders against limit.
        This allows users to have inactive (disabled) reminders that don't count.

        Returns:
            bool: True if user has capacity, False otherwise
        """
        if self.tier == 'PREMIUM':
            return True

        if self.reminders_limit == -1:
            return True

        # Count only active reminders for FREE tier
        from reminders.models import Reminder
        active_count = Reminder.objects.filter(
            user=self.user,
            is_active=True
        ).count()

        return active_count < self.reminders_limit

    def increment_posts_count(self, count=1):
        """
        Increment the posts count.

        Args:
            count: Number of posts to add (default: 1)
        """
        self.posts_count += count
        self.save(update_fields=['posts_count', 'updated_at'])
        logger.info(
            f"User {self.user.id} posts count incremented to {self.posts_count}",
            extra={'user_id': self.user.id, 'posts_count': self.posts_count}
        )

    def increment_reminders_count(self):
        """Increment the reminders count."""
        self.reminders_count += 1
        self.save(update_fields=['reminders_count', 'updated_at'])
        logger.info(
            f"User {self.user.id} reminders count incremented to {self.reminders_count}",
            extra={'user_id': self.user.id, 'reminders_count': self.reminders_count}
        )

    def decrement_reminders_count(self):
        """Decrement the reminders count."""
        if self.reminders_count > 0:
            self.reminders_count -= 1
            self.save(update_fields=['reminders_count', 'updated_at'])
            logger.info(
                f"User {self.user.id} reminders count decremented to {self.reminders_count}",
                extra={'user_id': self.user.id, 'reminders_count': self.reminders_count}
            )

    def get_usage_percentage(self):
        """
        Get usage percentage for posts.

        Returns:
            dict: Usage statistics with percentages
        """
        if self.tier == 'PREMIUM' or self.posts_limit == -1:
            posts_percentage = 0
        else:
            posts_percentage = (self.posts_count / self.posts_limit * 100) if self.posts_limit > 0 else 0

        if self.tier == 'PREMIUM' or self.reminders_limit == -1:
            reminders_percentage = 0
        else:
            reminders_percentage = (self.reminders_count / self.reminders_limit * 100) if self.reminders_limit > 0 else 0

        return {
            'posts_percentage': round(posts_percentage, 1),
            'reminders_percentage': round(reminders_percentage, 1),
            'is_premium': self.tier == 'PREMIUM',
        }

    def upgrade_to_premium(self):
        """Upgrade user to PREMIUM tier with unlimited limits."""
        self.tier = 'PREMIUM'
        self.posts_limit = -1  # Unlimited
        self.reminders_limit = -1  # Unlimited
        self.subscription_status = 'ACTIVE'
        self.save()
        logger.info(
            f"User {self.user.id} upgraded to PREMIUM",
            extra={'user_id': self.user.id, 'tier': 'PREMIUM'}
        )

    def downgrade_to_free(self):
        """
        Downgrade user to FREE tier with standard limits.

        Handles excess data:
        - Disables reminders beyond limit (keeps oldest reminders active)
        - Revokes Celery tasks for disabled reminders
        - Posts remain visible (limited by API to 100 most recent)
        """
        from reminders.models import Reminder
        from reminders.tasks import revoke_reminder_task

        # Update subscription tier and limits
        self.tier = 'FREE'
        self.posts_limit = 100
        self.reminders_limit = 1
        self.subscription_status = 'ACTIVE'
        self.dodo_subscription_id = None
        self.cancel_at_period_end = False

        # Handle excess reminders: disable all beyond limit
        # Keep oldest reminders active (user has more history with them)
        upcoming_reminders = Reminder.objects.filter(
            user=self.user,
            is_triggered=False
        ).order_by('created_at')  # Oldest first

        total_upcoming = upcoming_reminders.count()
        disabled_count = 0

        if total_upcoming > self.reminders_limit:
            # Disable reminders beyond limit (newer ones)
            excess_reminders = upcoming_reminders[self.reminders_limit:]

            for reminder in excess_reminders:
                reminder.is_active = False
                reminder.save(update_fields=['is_active', 'updated_at'])

                # Revoke scheduled Celery task
                if reminder.celery_task_id:
                    try:
                        revoke_reminder_task(reminder.celery_task_id)
                        logger.info(
                            f"Revoked task {reminder.celery_task_id} for reminder {reminder.id}",
                            extra={'user_id': self.user.id, 'reminder_id': reminder.id}
                        )
                    except Exception as e:
                        logger.warning(
                            f"Failed to revoke task {reminder.celery_task_id}: {str(e)}",
                            extra={'user_id': self.user.id, 'reminder_id': reminder.id}
                        )

                disabled_count += 1

        self.save()

        logger.info(
            f"User {self.user.id} downgraded to FREE: {disabled_count} reminders disabled",
            extra={
                'user_id': self.user.id,
                'tier': 'FREE',
                'total_reminders': total_upcoming,
                'disabled_reminders': disabled_count
            }
        )


class WebhookEvent(models.Model):
    """
    Track processed DodoPayments webhook events for idempotency.

    Prevents duplicate processing of webhook events by storing
    the unique webhook_id and tracking processing status.
    """

    webhook_id = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        help_text="Unique webhook identifier from webhook-id header"
    )
    event_type = models.CharField(
        max_length=100,
        help_text="Event type (e.g., subscription.active, payment.succeeded)"
    )
    payload = models.JSONField(
        help_text="Complete event data payload from DodoPayments"
    )
    processed = models.BooleanField(
        default=False,
        help_text="Whether this event has been processed successfully"
    )
    processed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp when event was processed"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When webhook event was received"
    )

    class Meta:
        db_table = 'webhook_events'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['webhook_id']),
            models.Index(fields=['event_type']),
            models.Index(fields=['processed', 'created_at']),
        ]

    def __str__(self):
        status = "processed" if self.processed else "pending"
        return f"{self.event_type} - {self.webhook_id} ({status})"
