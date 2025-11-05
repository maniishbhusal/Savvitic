from rest_framework import serializers
from django.contrib.auth import get_user_model

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model"""
    
    has_reddit_auth = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'reddit_id',
            'has_reddit_auth',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'reddit_id',
            'created_at',
            'updated_at',
        ]