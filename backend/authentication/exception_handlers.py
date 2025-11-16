"""
Custom exception handlers for authentication app
"""
from rest_framework.views import exception_handler
from .permissions import EmailVerificationRequired, EmailCollectionRequired


def custom_exception_handler(exc, context):
    """
    Custom exception handler to add 'code' field to error responses.

    This ensures that EmailVerificationRequired and EmailCollectionRequired
    exceptions return the proper error format with a 'code' field.
    """
    # Call REST framework's default exception handler first
    response = exception_handler(exc, context)

    if response is not None:
        # Add 'code' field for our custom exceptions
        if isinstance(exc, (EmailVerificationRequired, EmailCollectionRequired)):
            # Get the error code from the exception
            error_code = exc.default_code

            # Restructure response to include 'code' field
            response.data = {
                'error': str(exc.detail) if hasattr(exc, 'detail') else exc.default_detail,
                'code': error_code,
            }

    return response
