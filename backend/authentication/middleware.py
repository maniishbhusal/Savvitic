"""
Middleware for email verification enforcement.
"""
import logging
from django.http import JsonResponse
from django.conf import settings

logger = logging.getLogger(__name__)


class EmailVerificationMiddleware:
    """
    Middleware to enforce email verification for protected endpoints.

    Blocks access to certain endpoints if user hasn't verified their email.
    Exempts auth-related endpoints and email verification itself.
    """

    # Endpoints that don't require email verification
    EXEMPT_PATHS = [
        '/api/auth/',  # All auth endpoints
        '/api/admin/',  # Django admin
        '/admin/',  # Django admin (non-API)
        '/static/',  # Static files
        '/media/',  # Media files
    ]

    # Endpoints that specifically REQUIRE email verification
    PROTECTED_PATHS = [
        '/api/posts/import/',  # Reddit import
        '/api/subscriptions/create-checkout/',  # Premium upgrade
        '/api/subscriptions/cancel/',  # Cancel subscription
    ]

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Skip middleware if DEBUG is False and user is not authenticated
        if not request.user.is_authenticated:
            return self.get_response(request)

        # Check if path is exempt
        if self._is_exempt_path(request.path):
            return self.get_response(request)

        # Check if email verification is required for this path
        if self._requires_verification(request.path):
            user = request.user

            # Check if email collection is completed
            if not user.email_collection_completed:
                logger.warning(
                    f"User {user.id} attempted to access {request.path} without completing email collection",
                    extra={'user_id': user.id, 'path': request.path}
                )
                return JsonResponse(
                    {
                        'error': 'Email collection required',
                        'code': 'EMAIL_COLLECTION_REQUIRED',
                        'detail': 'Please provide your email address to access this feature.'
                    },
                    status=403
                )

            # Check if email is verified
            if not user.email_verified:
                logger.warning(
                    f"User {user.id} attempted to access {request.path} without verified email",
                    extra={'user_id': user.id, 'path': request.path}
                )
                return JsonResponse(
                    {
                        'error': 'Email verification required',
                        'code': 'EMAIL_VERIFICATION_REQUIRED',
                        'detail': 'Please verify your email address to access this feature.'
                    },
                    status=403
                )

        return self.get_response(request)

    def _is_exempt_path(self, path):
        """Check if the path is exempt from email verification"""
        return any(path.startswith(exempt_path) for exempt_path in self.EXEMPT_PATHS)

    def _requires_verification(self, path):
        """Check if the path requires email verification"""
        return any(path.startswith(protected_path) for protected_path in self.PROTECTED_PATHS)
