"""
Serializers for tags app.
"""

from rest_framework import serializers
from .models import Tag


class TagSerializer(serializers.ModelSerializer):
    """
    Serializer for Tag model.
    Handles creation and updates of tags.
    """
    class Meta:
        model = Tag
        fields = ['id', 'name', 'color', 'created_at']
        read_only_fields = ['id', 'created_at']

    def validate_color(self, value):
        """Validate that color is a valid hex code"""
        if not value.startswith('#') or len(value) != 7:
            raise serializers.ValidationError(
                "Color must be a valid hex code (e.g., #3B82F6)"
            )
        try:
            int(value[1:], 16)
        except ValueError:
            raise serializers.ValidationError(
                "Color must be a valid hex code (e.g., #3B82F6)"
            )
        return value.upper()

    def validate_name(self, value):
        """Validate tag name length and content"""
        value = value.strip()
        if len(value) < 1:
            raise serializers.ValidationError("Tag name cannot be empty")
        if len(value) > 50:
            raise serializers.ValidationError("Tag name cannot exceed 50 characters")
        return value

    def validate(self, attrs):
        """Validate unique constraint for user + name"""
        user = self.context['request'].user
        name = attrs.get('name', '').strip()

        # Check for duplicate tag name for this user (only on create)
        if not self.instance:  # Creating new tag
            if Tag.objects.filter(user=user, name=name).exists():
                raise serializers.ValidationError({
                    'name': 'You already have a tag with this name'
                })

        # Check for duplicate on update (if name is being changed)
        elif 'name' in attrs and self.instance.name != name:
            if Tag.objects.filter(user=user, name=name).exists():
                raise serializers.ValidationError({
                    'name': 'You already have a tag with this name'
                })

        return attrs

    def create(self, validated_data):
        """Create tag with authenticated user"""
        user = self.context['request'].user
        validated_data['user'] = user
        return super().create(validated_data)


class TagWithCountSerializer(serializers.ModelSerializer):
    """
    Serializer for Tag model with post count.
    Used for displaying tags with their usage statistics.
    """
    post_count = serializers.SerializerMethodField()

    class Meta:
        model = Tag
        fields = ['id', 'name', 'color', 'created_at', 'post_count']
        read_only_fields = ['id', 'created_at', 'post_count']

    def get_post_count(self, obj):
        """Get count of posts with this tag"""
        return obj.posts.filter(is_deleted=False).count()
