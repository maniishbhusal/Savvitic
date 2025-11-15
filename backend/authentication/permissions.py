"""
Custom DRF permission classes for authentication app
"""
import logging
from rest_framework.permissions import BasePermission
from rest_framework.exceptions import PermissionDenied

logger = logging.getLogger(__name__)


class EmailVerificationRequired(PermissionDenied):
    """Custom exception for email verification requirement"""
    status_code = 403
    default_detail = "Email verification required to access this feature."
    default_code = "EMAIL_VERIFICATION_REQUIRED"


class EmailCollectionRequired(PermissionDenied):
    """Custom exception for email collection requirement"""
    status_code = 403
    default_detail = "Email collection required. Please provide your email address to access this feature."
    default_code = "EMAIL_COLLECTION_REQUIRED"


class IsEmailVerified(BasePermission):
    """
    Permission class to check if user has verified their email.

    This should be used on endpoints that require email verification,
    such as importing posts or creating premium subscriptions.

    Usage:
        permission_classes = [IsAuthenticated, IsEmailVerified]

    Raises:
        EmailCollectionRequired: If user hasn't provided their email
        EmailVerificationRequired: If user hasn't verified their email
    """

    def has_permission(self, request, view):
        """
        Check if user is authenticated and has verified email.
        """
        # First check if user is authenticated
        if not request.user or not request.user.is_authenticated:
            return False

        user = request.user

        # Check if email collection is completed
        if not user.email_collection_completed:
            logger.warning(
                f"User {user.id} attempted to access without completing email collection",
                extra={'user_id': user.id}
            )
            raise EmailCollectionRequired()

        # Check if email is verified
        if not user.email_verified:
            logger.warning(
                f"User {user.id} attempted to access without verified email",
                extra={'user_id': user.id, 'email': user.email}
            )
            raise EmailVerificationRequired()

        return True
