"""
Serializers for posts app.
"""

from rest_framework import serializers
from .models import SavedPost, ImportJob
from tags.serializers import TagSerializer


class SavedPostSerializer(serializers.ModelSerializer):
    """
    Serializer for SavedPost - List view with minimal fields.
    """
    tags = TagSerializer(many=True, read_only=True)

    class Meta:
        model = SavedPost
        fields = [
            "id",
            "reddit_post_id",
            "title",
            "content",
            "author",
            "subreddit",
            "post_type",
            "url",
            "thumbnail",
            "score",
            "num_comments",
            "saved_at",
            "reddit_created_at",
            "notes",
            "tags"
        ]
        read_only_fields = [
            "id",
            "reddit_post_id",
            "title",
            "content",
            "author",
            "subreddit",
            "post_type",
            "url",
            "thumbnail",
            "score",
            "num_comments",
            "saved_at",
            "reddit_created_at",
        ]


class SavedPostDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for SavedPost - Detail view with all fields including notes and tags.
    """
    tags = TagSerializer(many=True, read_only=True)

    class Meta:
        model = SavedPost
        fields = [
            "id",
            "reddit_post_id",
            "title",
            "content",
            "author",
            "subreddit",
            "post_type",
            "url",
            "thumbnail",
            "score",
            "num_comments",
            "reddit_created_at",
            "saved_at",
            "last_synced_at",
            "notes",
            "tags",
            "is_deleted",
        ]
        read_only_fields = [
            "id",
            "reddit_post_id",
            "title",
            "content",
            "author",
            "subreddit",
            "post_type",
            "url",
            "thumbnail",
            "score",
            "num_comments",
            "reddit_created_at",
            "saved_at",
            "last_synced_at",
            "is_deleted",
        ]

    def validate_notes(self, value):
        """Validate notes field"""
        if len(value) > 5000:
            raise serializers.ValidationError("Notes cannot exceed 5000 characters")
        return value


class ImportJobSerializer(serializers.ModelSerializer):
    """
    Serializer for ImportJob with progress information.
    """

    progress_percentage = serializers.ReadOnlyField()
    is_complete = serializers.ReadOnlyField()

    class Meta:
        model = ImportJob
        fields = [
            "id",
            "status",
            "total_items",
            "processed_items",
            "failed_items",
            "progress_percentage",
            "is_complete",
            "started_at",
            "completed_at",
            "estimated_time_remaining",
            "error_message",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "total_items",
            "processed_items",
            "failed_items",
            "progress_percentage",
            "is_complete",
            "started_at",
            "completed_at",
            "estimated_time_remaining",
            "error_message",
            "created_at",
        ]
