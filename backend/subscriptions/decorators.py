"""Decorators for subscription limit enforcement."""

import logging
from functools import wraps
from .exceptions import UsageLimitExceeded

logger = logging.getLogger(__name__)


def require_posts_limit(view_func):
    """
    Decorator to check if user can import more posts before executing view.

    Usage:
        @require_posts_limit
        def my_view(request):
            # This code only runs if user has capacity
            pass

    Raises:
        UsageLimitExceeded: If user has reached their post limit
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        user = request.user

        # Get user subscription
        if not hasattr(user, 'subscription'):
            logger.error(
                f"User {user.id} has no subscription",
                extra={'user_id': user.id}
            )
            raise UsageLimitExceeded(
                detail="No subscription found. Please contact support.",
                limit_type='posts'
            )

        subscription = user.subscription

        # Check if user can import more posts
        if not subscription.can_import_more_posts():
            logger.warning(
                f"User {user.id} exceeded post limit: {subscription.posts_count}/{subscription.posts_limit}",
                extra={
                    'user_id': user.id,
                    'posts_count': subscription.posts_count,
                    'posts_limit': subscription.posts_limit,
                    'tier': subscription.tier
                }
            )
            raise UsageLimitExceeded(limit_type='posts')

        return view_func(request, *args, **kwargs)

    return wrapper


def require_reminders_limit(view_func):
    """
    Decorator to check if user can create more reminders before executing view.

    Usage:
        @require_reminders_limit
        def my_view(request):
            # This code only runs if user has capacity
            pass

    Raises:
        UsageLimitExceeded: If user has reached their reminder limit
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        user = request.user

        # Get user subscription
        if not hasattr(user, 'subscription'):
            logger.error(
                f"User {user.id} has no subscription",
                extra={'user_id': user.id}
            )
            raise UsageLimitExceeded(
                detail="No subscription found. Please contact support.",
                limit_type='reminders'
            )

        subscription = user.subscription

        # Check if user can create more reminders
        if not subscription.can_create_reminder():
            logger.warning(
                f"User {user.id} exceeded reminder limit: {subscription.reminders_count}/{subscription.reminders_limit}",
                extra={
                    'user_id': user.id,
                    'reminders_count': subscription.reminders_count,
                    'reminders_limit': subscription.reminders_limit,
                    'tier': subscription.tier
                }
            )
            raise UsageLimitExceeded(limit_type='reminders')

        return view_func(request, *args, **kwargs)

    return wrapper
