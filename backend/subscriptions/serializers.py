"""Serializers for subscriptions app."""

from rest_framework import serializers
from .models import UserSubscription


class UserSubscriptionSerializer(serializers.ModelSerializer):
    """Serializer for UserSubscription model."""

    usage_stats = serializers.SerializerMethodField()

    class Meta:
        model = UserSubscription
        fields = [
            'id',
            'tier',
            'posts_limit',
            'posts_count',
            'reminders_limit',
            'reminders_count',
            'subscription_status',
            'current_period_start',
            'current_period_end',
            'cancel_at_period_end',
            'usage_stats',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'posts_count',
            'reminders_count',
            'created_at',
            'updated_at',
        ]

    def get_usage_stats(self, obj):
        """Get usage statistics with percentages."""
        return obj.get_usage_percentage()


class UsageStatsSerializer(serializers.Serializer):
    """Read-only serializer for usage statistics display."""

    tier = serializers.CharField()
    posts_used = serializers.IntegerField(source='posts_count')
    posts_limit = serializers.IntegerField()
    reminders_used = serializers.IntegerField(source='reminders_count')
    reminders_limit = serializers.IntegerField()
    posts_percentage = serializers.SerializerMethodField()
    reminders_percentage = serializers.SerializerMethodField()
    is_premium = serializers.SerializerMethodField()
    can_import_more = serializers.SerializerMethodField()
    can_create_reminder = serializers.SerializerMethodField()

    def get_posts_percentage(self, obj):
        """Get posts usage percentage."""
        stats = obj.get_usage_percentage()
        return stats['posts_percentage']

    def get_reminders_percentage(self, obj):
        """Get reminders usage percentage."""
        stats = obj.get_usage_percentage()
        return stats['reminders_percentage']

    def get_is_premium(self, obj):
        """Check if user is premium."""
        return obj.tier == 'PREMIUM'

    def get_can_import_more(self, obj):
        """Check if user can import more posts."""
        return obj.can_import_more_posts()

    def get_can_create_reminder(self, obj):
        """Check if user can create more reminders."""
        return obj.can_create_reminder()
