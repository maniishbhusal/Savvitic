"""
Celery tasks for authentication app
"""
import logging
from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def send_verification_email_task(self, user_id):
    """
    Send email verification email to user.

    Args:
        user_id: ID of the user to send verification email to

    Returns:
        dict: Success status and message
    """
    from authentication.models import User

    try:
        # Get user
        user = User.objects.get(id=user_id)

        if not user.notification_email:
            logger.warning(
                f"Cannot send verification email: user {user_id} has no notification_email"
            )
            return {
                'success': False,
                'error': 'No notification email set'
            }

        if not user.email_verification_token:
            logger.warning(
                f"Cannot send verification email: user {user_id} has no verification token"
            )
            return {
                'success': False,
                'error': 'No verification token generated'
            }

        # Build verification link
        frontend_url = settings.FRONTEND_URL.rstrip('/')
        verification_link = f"{frontend_url}/verify-email/{user.email_verification_token}"

        # Prepare context for email templates
        context = {
            'username': user.username,
            'email': user.notification_email,
            'verification_link': verification_link,
            'expiry_hours': settings.EMAIL_VERIFICATION_EXPIRY_HOURS,
            'frontend_url': frontend_url,
        }

        # Render HTML and plain text versions
        html_message = render_to_string(
            'authentication/email/verify_email.html',
            context
        )
        plain_message = render_to_string(
            'authentication/email/verify_email.txt',
            context
        )

        # Send email
        send_mail(
            subject='Verify Your Email - Savvitic',
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.notification_email],
            html_message=html_message,
            fail_silently=False,
        )

        logger.info(
            f"Verification email sent successfully to user {user_id} at {user.notification_email}",
            extra={'user_id': user_id, 'email': user.notification_email}
        )

        return {
            'success': True,
            'message': 'Verification email sent successfully'
        }

    except User.DoesNotExist:
        logger.error(
            f"Cannot send verification email: user {user_id} not found"
        )
        return {
            'success': False,
            'error': 'User not found'
        }

    except Exception as e:
        logger.error(
            f"Error sending verification email to user {user_id}: {str(e)}",
            exc_info=True,
            extra={'user_id': user_id}
        )

        # Retry with exponential backoff
        try:
            raise self.retry(
                exc=e,
                countdown=60 * (2 ** self.request.retries)  # 1min, 2min, 4min
            )
        except self.MaxRetriesExceededError:
            logger.error(
                f"Max retries exceeded for sending verification email to user {user_id}",
                extra={'user_id': user_id}
            )
            return {
                'success': False,
                'error': f'Failed to send email after {self.max_retries} retries'
            }
