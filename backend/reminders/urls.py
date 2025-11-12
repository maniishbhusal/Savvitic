from django.urls import path
from .views import (
    ReminderListCreateView,
    ReminderDetailView,
    MarkReminderReadView,
    UnreadCountView,
    SendTestEmailView,
)

urlpatterns = [
    # List and create reminders
    path("", ReminderListCreateView.as_view(), name="reminder-list-create"),
    # Unread count for notification badge
    path("unread-count/", UnreadCountView.as_view(), name="unread-count"),
    # Send test email
    path("send-test-email/", SendTestEmailView.as_view(), name="send-test-email"),
    # Reminder detail, update, delete
    path("<int:reminder_id>/", ReminderDetailView.as_view(), name="reminder-detail"),
    # Mark reminder as read
    path(
        "<int:reminder_id>/mark-read/",
        MarkReminderReadView.as_view(),
        name="mark-read",
    ),
]
