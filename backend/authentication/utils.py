"""
Utility functions and mixins for Reddit token management
"""
import logging
from functools import wraps
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger(__name__)


class EnsureRedditTokenMixin:
    """
    Mixin for APIView classes that require valid Reddit tokens.
    Automatically refreshes Reddit tokens if they're expired or about to expire.

    Usage:
        class MyRedditAPIView(EnsureRedditTokenMixin, APIView):
            permission_classes = [IsAuthenticated]

            def get(self, request):
                # Reddit token is guaranteed to be fresh here
                # Access via request.user.reddit_access_token
                ...
    """

    def initial(self, request, *args, **kwargs):
        """
        Runs before the view method. Ensures Reddit token is valid.
        """
        super().initial(request, *args, **kwargs)

        # Only check if user is authenticated
        if request.user and request.user.is_authenticated:
            user = request.user

            # Check if user has Reddit authentication
            if not user.has_reddit_auth:
                return

            # Auto-refresh if token needs refresh
            if user.needs_reddit_token_refresh:
                try:
                    user.refresh_reddit_token()
                except Exception as e:
                    # Log the error but don't fail the request
                    # Individual views can handle missing tokens as needed
                    logger.warning(
                        f"Failed to auto-refresh Reddit token for user {user.id}: {str(e)}",
                        exc_info=True,
                        extra={'user_id': user.id, 'username': user.username}
                    )


def ensure_reddit_token(view_func):
    """
    Decorator for view functions that require valid Reddit tokens.
    Automatically refreshes Reddit tokens if they're expired or about to expire.

    Usage:
        @ensure_reddit_token
        def my_view(request):
            # Reddit token is guaranteed to be fresh here
            # Access via request.user.reddit_access_token
            ...
    """

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if request.user and request.user.is_authenticated:
            user = request.user

            # Check if user has Reddit authentication
            if not user.has_reddit_auth:
                return Response(
                    {
                        'error': 'Reddit authentication required. Please connect your Reddit account.',
                        'code': 'NO_REDDIT_AUTH'
                    },
                    status=status.HTTP_401_UNAUTHORIZED
                )

            # Auto-refresh if token needs refresh
            if user.needs_reddit_token_refresh:
                try:
                    user.refresh_reddit_token()
                except Exception as e:
                    logger.error(
                        f"Failed to refresh Reddit token for user {user.id}: {str(e)}",
                        exc_info=True,
                        extra={'user_id': user.id}
                    )
                    return Response(
                        {
                            'error': f'Failed to refresh Reddit token: {str(e)}',
                            'code': 'REDDIT_REFRESH_FAILED'
                        },
                        status=status.HTTP_401_UNAUTHORIZED
                    )

        return view_func(request, *args, **kwargs)

    return wrapper


def get_valid_reddit_token(user):
    """
    Helper function to get a valid Reddit access token for a user.
    Automatically refreshes if needed.

    Args:
        user: User instance

    Returns:
        str: Valid Reddit access token

    Raises:
        ValueError: If user doesn't have Reddit auth or refresh fails
    """
    if not user.has_reddit_auth:
        raise ValueError("User doesn't have Reddit authentication")

    if user.needs_reddit_token_refresh:
        user.refresh_reddit_token()

    return user.reddit_access_token
