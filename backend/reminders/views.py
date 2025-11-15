import logging
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db.models import Q

from authentication.permissions import IsEmailVerified
from .models import Reminder
from .serializers import (
    ReminderSerializer,
    ReminderListSerializer,
    ReminderDetailSerializer,
)
from .tasks import schedule_reminder, revoke_reminder_task
from subscriptions.exceptions import UsageLimitExceeded

logger = logging.getLogger(__name__)


class ReminderListCreateView(APIView):
    """
    GET /api/reminders/ - List user's reminders with optional filters
    POST /api/reminders/ - Create a new reminder (with subscription limit check)

    Requires:
    - User authentication
    - Verified email address
    """

    permission_classes = [IsAuthenticated, IsEmailVerified]

    def get(self, request):
        """
        List user's reminders with optional filtering.

        Query params:
        - filter: 'upcoming', 'triggered', or 'all' (default: 'all')
        - post: filter by post ID (optional)
        - limit: number of results (default: 20)
        - offset: pagination offset (default: 0)
        """
        try:
            # Get query parameters
            filter_type = request.query_params.get("filter", "all")
            post_id = request.query_params.get("post")
            limit = int(request.query_params.get("limit", 20))
            offset = int(request.query_params.get("offset", 0))

            # Base queryset: user's reminders only
            queryset = Reminder.objects.filter(user=request.user).select_related(
                "user", "post"
            )

            # Filter by post ID if provided
            if post_id:
                queryset = queryset.filter(post_id=post_id)

            # Apply status filters
            if filter_type == "upcoming":
                queryset = queryset.filter(is_triggered=False)
            elif filter_type == "triggered":
                queryset = queryset.filter(is_triggered=True)
            # 'all' returns everything (no additional filter)

            # Order by reminder_date (descending - most recent first)
            queryset = queryset.order_by("-reminder_date")

            # Get total count before pagination
            total_count = queryset.count()

            # Apply pagination
            reminders = queryset[offset : offset + limit]

            # Serialize
            serializer = ReminderListSerializer(reminders, many=True)

            logger.info(
                f"User {request.user.id} listed reminders",
                extra={
                    "user_id": request.user.id,
                    "filter": filter_type,
                    "post_id": post_id,
                    "count": len(serializer.data),
                },
            )

            return Response(
                {
                    "count": total_count,
                    "limit": limit,
                    "offset": offset,
                    "results": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        except ValueError as e:
            logger.warning(
                f"Invalid pagination parameters: {str(e)}",
                extra={"user_id": request.user.id},
            )
            return Response(
                {"error": "Invalid limit or offset parameter", "code": "INVALID_PARAMS"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            logger.error(
                f"Error listing reminders: {str(e)}",
                exc_info=True,
                extra={"user_id": request.user.id},
            )
            return Response(
                {"error": "Failed to retrieve reminders", "code": "SERVER_ERROR"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def post(self, request):
        """
        Create a new reminder.

        Checks subscription limits before creating.
        Increments reminders_count on success.
        """
        try:
            # Check subscription limit before creating
            if not request.user.subscription.can_create_reminder():
                logger.warning(
                    f"User {request.user.id} exceeded reminders limit",
                    extra={
                        "user_id": request.user.id,
                        "current_count": request.user.subscription.reminders_count,
                        "limit": request.user.subscription.reminders_limit,
                    },
                )
                raise UsageLimitExceeded(limit_type="reminders")

            # Create serializer with request context
            serializer = ReminderSerializer(
                data=request.data, context={"request": request}
            )

            if not serializer.is_valid():
                logger.warning(
                    f"Invalid reminder data: {serializer.errors}",
                    extra={"user_id": request.user.id},
                )
                return Response(
                    serializer.errors, status=status.HTTP_400_BAD_REQUEST
                )

            # Save reminder with user
            reminder = serializer.save(user=request.user)

            # Increment subscription reminders count
            request.user.subscription.increment_reminders_count()

            # Schedule Celery task to trigger at exact time
            schedule_reminder(reminder)

            # Return detailed reminder with post info
            response_serializer = ReminderDetailSerializer(reminder)

            logger.info(
                f"User {request.user.id} created reminder {reminder.id}",
                extra={
                    "user_id": request.user.id,
                    "reminder_id": reminder.id,
                    "post_id": reminder.post.id,
                    "reminder_date": reminder.reminder_date.isoformat(),
                },
            )

            return Response(
                response_serializer.data, status=status.HTTP_201_CREATED
            )

        except UsageLimitExceeded as e:
            # Already logged by decorator
            return Response(
                {"error": str(e), "code": "LIMIT_EXCEEDED"},
                status=status.HTTP_402_PAYMENT_REQUIRED,
            )
        except Exception as e:
            logger.error(
                f"Error creating reminder: {str(e)}",
                exc_info=True,
                extra={"user_id": request.user.id},
            )
            return Response(
                {"error": "Failed to create reminder", "code": "SERVER_ERROR"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class ReminderDetailView(APIView):
    """
    GET /api/reminders/{id}/ - Get reminder details
    PATCH /api/reminders/{id}/ - Update reminder
    DELETE /api/reminders/{id}/ - Delete reminder

    Requires:
    - User authentication
    - Verified email address
    """

    permission_classes = [IsAuthenticated, IsEmailVerified]

    def get_object(self, reminder_id, user):
        """Get reminder and verify ownership"""
        try:
            reminder = Reminder.objects.select_related("user", "post").get(
                id=reminder_id, user=user
            )
            return reminder
        except Reminder.DoesNotExist:
            return None

    def get(self, request, reminder_id):
        """Get reminder details"""
        reminder = self.get_object(reminder_id, request.user)

        if not reminder:
            return Response(
                {"error": "Reminder not found", "code": "NOT_FOUND"},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ReminderDetailSerializer(reminder)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request, reminder_id):
        """
        Update reminder (date and/or message).

        If reminder_date is changed, resets is_triggered to False.
        """
        reminder = self.get_object(reminder_id, request.user)

        if not reminder:
            return Response(
                {"error": "Reminder not found", "code": "NOT_FOUND"},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            # Check if reminder_date is being changed
            old_date = reminder.reminder_date
            new_date = request.data.get("reminder_date")

            # Update reminder
            serializer = ReminderSerializer(
                reminder,
                data=request.data,
                partial=True,
                context={"request": request},
            )

            if not serializer.is_valid():
                return Response(
                    serializer.errors, status=status.HTTP_400_BAD_REQUEST
                )

            updated_reminder = serializer.save()

            # If date changed and reminder was triggered, reset is_triggered
            if new_date and str(old_date) != str(new_date):
                # Revoke old scheduled task
                revoke_reminder_task(reminder)

                if updated_reminder.is_triggered:
                    updated_reminder.is_triggered = False
                    updated_reminder.triggered_at = None
                    updated_reminder.save(
                        update_fields=["is_triggered", "triggered_at"]
                    )

                # Schedule new task with updated date
                schedule_reminder(updated_reminder)

            logger.info(
                f"User {request.user.id} updated reminder {reminder_id}",
                extra={
                    "user_id": request.user.id,
                    "reminder_id": reminder_id,
                    "date_changed": new_date is not None,
                },
            )

            response_serializer = ReminderDetailSerializer(updated_reminder)
            return Response(response_serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(
                f"Error updating reminder {reminder_id}: {str(e)}",
                exc_info=True,
                extra={"user_id": request.user.id},
            )
            return Response(
                {"error": "Failed to update reminder", "code": "SERVER_ERROR"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def delete(self, request, reminder_id):
        """Delete reminder and decrement subscription count"""
        reminder = self.get_object(reminder_id, request.user)

        if not reminder:
            return Response(
                {"error": "Reminder not found", "code": "NOT_FOUND"},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            # Revoke scheduled task before deleting
            revoke_reminder_task(reminder)

            reminder.delete()

            # Decrement subscription reminders count
            request.user.subscription.decrement_reminders_count()

            logger.info(
                f"User {request.user.id} deleted reminder {reminder_id}",
                extra={"user_id": request.user.id, "reminder_id": reminder_id},
            )

            return Response(status=status.HTTP_204_NO_CONTENT)

        except Exception as e:
            logger.error(
                f"Error deleting reminder {reminder_id}: {str(e)}",
                exc_info=True,
                extra={"user_id": request.user.id},
            )
            return Response(
                {"error": "Failed to delete reminder", "code": "SERVER_ERROR"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class MarkReminderReadView(APIView):
    """
    POST /api/reminders/{id}/mark-read/ - Mark reminder as read

    Requires:
    - User authentication
    - Verified email address
    """

    permission_classes = [IsAuthenticated, IsEmailVerified]

    def post(self, request, reminder_id):
        """Mark reminder as read"""
        try:
            reminder = Reminder.objects.get(id=reminder_id, user=request.user)

            if not reminder.is_read:
                reminder.mark_as_read()

                logger.info(
                    f"User {request.user.id} marked reminder {reminder_id} as read",
                    extra={"user_id": request.user.id, "reminder_id": reminder_id},
                )

            serializer = ReminderDetailSerializer(reminder)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Reminder.DoesNotExist:
            return Response(
                {"error": "Reminder not found", "code": "NOT_FOUND"},
                status=status.HTTP_404_NOT_FOUND,
            )
        except Exception as e:
            logger.error(
                f"Error marking reminder {reminder_id} as read: {str(e)}",
                exc_info=True,
                extra={"user_id": request.user.id},
            )
            return Response(
                {"error": "Failed to mark reminder as read", "code": "SERVER_ERROR"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class UnreadCountView(APIView):
    """
    GET /api/reminders/unread-count/ - Get count of unread triggered reminders
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get unread reminder count for notification badge"""
        try:
            unread_count = Reminder.objects.filter(
                user=request.user, is_triggered=True, is_read=False
            ).count()

            return Response(
                {"unread_count": unread_count}, status=status.HTTP_200_OK
            )

        except Exception as e:
            logger.error(
                f"Error getting unread count: {str(e)}",
                exc_info=True,
                extra={"user_id": request.user.id},
            )
            return Response(
                {"error": "Failed to get unread count", "code": "SERVER_ERROR"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class SendTestEmailView(APIView):
    """
    POST /api/reminders/send-test-email/ - Send test reminder email
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Send a test reminder email to verify email configuration"""
        from django.core.mail import send_mail
        from django.template.loader import render_to_string
        from django.conf import settings

        try:
            # Get email from request body
            email = request.data.get("email")

            if not email:
                return Response(
                    {"error": "Email address is required", "code": "MISSING_EMAIL"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Validate email format
            from django.core.validators import validate_email
            from django.core.exceptions import ValidationError

            try:
                validate_email(email)
            except ValidationError:
                return Response(
                    {"error": "Invalid email address", "code": "INVALID_EMAIL"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Prepare email context with sample data
            context = {
                "username": request.user.username,
                "post_title": "Your Saved Reddit Post",
                "post_subreddit": "example",
                "post_url": "https://reddit.com/r/example",
                "custom_message": "This is a test reminder to verify your email notifications are working correctly.",
                "dashboard_link": f"{settings.FRONTEND_URL}/dashboard",
                "settings_link": f"{settings.FRONTEND_URL}/settings",
            }

            # Render email templates
            subject = "[Savvitic] Test Reminder"
            html_message = render_to_string("reminders/email/reminder.html", context)
            plain_message = render_to_string("reminders/email/reminder.txt", context)

            # Send test email
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                html_message=html_message,
                fail_silently=False,
            )

            logger.info(
                f"Test email sent to {email} for user {request.user.id}",
                extra={"user_id": request.user.id, "email": email},
            )

            return Response(
                {
                    "success": True,
                    "message": f"Test email sent to {email}",
                },
                status=status.HTTP_200_OK,
            )

        except Exception as e:
            logger.error(
                f"Error sending test email: {str(e)}",
                exc_info=True,
                extra={"user_id": request.user.id, "email": email if 'email' in locals() else None},
            )
            return Response(
                {"error": "Failed to send test email", "code": "EMAIL_SEND_FAILED"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
