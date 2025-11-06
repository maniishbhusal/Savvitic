"""Custom exceptions for subscriptions app."""

from rest_framework.exceptions import APIException
from rest_framework import status


class UsageLimitExceeded(APIException):
    """Exception raised when user exceeds their tier usage limit."""

    status_code = status.HTTP_402_PAYMENT_REQUIRED
    default_detail = 'Usage limit exceeded for your subscription tier.'
    default_code = 'usage_limit_exceeded'

    def __init__(self, detail=None, limit_type='posts'):
        """
        Initialize exception with custom detail message.

        Args:
            detail: Custom error message
            limit_type: Type of limit exceeded ('posts' or 'reminders')
        """
        if detail is None:
            if limit_type == 'posts':
                detail = 'You have reached your post import limit. Upgrade to Premium for unlimited posts.'
            elif limit_type == 'reminders':
                detail = 'You have reached your reminder limit. Upgrade to Premium for unlimited reminders.'

        super().__init__(detail=detail)
        self.limit_type = limit_type
