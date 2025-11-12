from rest_framework import serializers
from django.contrib.auth import get_user_model

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model"""

    has_reddit_auth = serializers.BooleanField(read_only=True)
    is_reddit_token_expired = serializers.BooleanField(read_only=True)
    needs_reddit_token_refresh = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'reddit_id',
            'notification_email',
            'email_notifications_enabled',
            'has_reddit_auth',
            'is_reddit_token_expired',
            'needs_reddit_token_refresh',
            'reddit_token_expires_at',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'reddit_id',
            'reddit_token_expires_at',
            'created_at',
            'updated_at',
        ]