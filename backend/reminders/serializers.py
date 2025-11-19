from rest_framework import serializers
from django.utils import timezone
from .models import Reminder
from posts.models import SavedPost


class PostBasicSerializer(serializers.ModelSerializer):
    """Basic post info for reminders"""

    class Meta:
        model = SavedPost
        fields = ["id", "title", "subreddit", "thumbnail", "url"]


class ReminderSerializer(serializers.ModelSerializer):
    """
    Basic Reminder serializer for CRUD operations with validation.
    Used for create and update operations.
    """

    class Meta:
        model = Reminder
        fields = [
            "id",
            "post",
            "reminder_date",
            "message",
            "is_active",
            "is_triggered",
            "is_read",
            "triggered_at",
            "read_at",
            "email_sent_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "is_active",
            "is_triggered",
            "is_read",
            "triggered_at",
            "read_at",
            "email_sent_at",
            "created_at",
            "updated_at",
        ]

    def validate_reminder_date(self, value):
        """Validate that reminder_date is in the future"""
        if value <= timezone.now():
            raise serializers.ValidationError(
                "Reminder date must be in the future."
            )
        return value

    def validate_post(self, value):
        """Validate that post belongs to the requesting user"""
        request = self.context.get("request")
        if request and request.user:
            if value.user != request.user:
                raise serializers.ValidationError(
                    "You can only create reminders for your own posts."
                )
        return value


class ReminderListSerializer(serializers.ModelSerializer):
    """
    Reminder serializer for list view.
    Includes basic post information (title, subreddit, thumbnail).
    """

    post = PostBasicSerializer(read_only=True)

    class Meta:
        model = Reminder
        fields = [
            "id",
            "post",
            "reminder_date",
            "message",
            "is_active",
            "is_triggered",
            "is_read",
            "triggered_at",
            "read_at",
            "email_sent_at",
            "created_at",
        ]


class ReminderDetailSerializer(serializers.ModelSerializer):
    """
    Detailed Reminder serializer with full post details.
    Used for detail view and when full context is needed.
    """

    post = PostBasicSerializer(read_only=True)

    class Meta:
        model = Reminder
        fields = [
            "id",
            "post",
            "reminder_date",
            "message",
            "is_active",
            "is_triggered",
            "is_read",
            "is_snoozed",
            "triggered_at",
            "read_at",
            "email_sent_at",
            "created_at",
            "updated_at",
        ]
