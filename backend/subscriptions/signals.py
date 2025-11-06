"""Signals for subscriptions app."""

import logging
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings

from .models import UserSubscription

logger = logging.getLogger(__name__)


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_subscription(sender, instance, created, **kwargs):
    """
    Auto-create UserSubscription when a new User is created.

    Signal handler that creates a FREE tier subscription for every new user.
    """
    if created:
        UserSubscription.objects.create(
            user=instance,
            tier='FREE',
            posts_limit=100,
            reminders_limit=1,
        )
        logger.info(
            f"Created FREE subscription for user {instance.id}",
            extra={'user_id': instance.id}
        )
