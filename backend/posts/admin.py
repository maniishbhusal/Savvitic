"""
Admin configuration for posts app.
"""

from django.contrib import admin
from .models import SavedPost, ImportJob


@admin.register(SavedPost)
class SavedPostAdmin(admin.ModelAdmin):
    """Admin interface for SavedPost model"""

    list_display = [
        "title_truncated",
        "user",
        "subreddit",
        "post_type",
        "author",
        "score",
        "tags_display",
        "saved_at",
        "is_deleted",
    ]
    list_filter = ["post_type", "subreddit", "is_deleted", "saved_at", "tags"]
    search_fields = ["title", "content", "author", "subreddit", "reddit_post_id"]
    filter_horizontal = ["tags"]
    readonly_fields = ["reddit_post_id", "saved_at", "last_synced_at", "deleted_at"]
    date_hierarchy = "saved_at"
    ordering = ["-saved_at"]

    fieldsets = (
        (
            "Post Information",
            {
                "fields": (
                    "user",
                    "reddit_post_id",
                    "title",
                    "content",
                    "author",
                    "subreddit",
                    "post_type",
                )
            },
        ),
        (
            "Media",
            {"fields": ("url", "thumbnail")},
        ),
        (
            "Stats",
            {"fields": ("score", "num_comments", "reddit_created_at")},
        ),
        (
            "User Data",
            {"fields": ("notes", "tags")},
        ),
        (
            "Meta",
            {
                "fields": ("saved_at", "last_synced_at", "is_deleted", "deleted_at"),
                "classes": ("collapse",),
            },
        ),
    )

    def title_truncated(self, obj):
        """Display truncated title"""
        return obj.title[:75] + "..." if len(obj.title) > 75 else obj.title

    title_truncated.short_description = "Title"

    def tags_display(self, obj):
        """Display tags as comma-separated list"""
        tags = obj.tags.all()
        if tags:
            return ", ".join([tag.name for tag in tags])
        return "-"

    tags_display.short_description = "Tags"


@admin.register(ImportJob)
class ImportJobAdmin(admin.ModelAdmin):
    """Admin interface for ImportJob model"""

    list_display = [
        "id",
        "user",
        "status",
        "progress_display",
        "failed_items",
        "started_at",
        "completed_at",
    ]
    list_filter = ["status", "started_at", "completed_at"]
    search_fields = ["user__username", "user__reddit_username", "error_message"]
    readonly_fields = [
        "created_at",
        "updated_at",
        "started_at",
        "completed_at",
        "progress_percentage",
    ]
    date_hierarchy = "created_at"
    ordering = ["-created_at"]

    fieldsets = (
        (
            "Job Information",
            {"fields": ("user", "status")},
        ),
        (
            "Progress",
            {
                "fields": (
                    "total_items",
                    "processed_items",
                    "failed_items",
                    "progress_percentage",
                    "estimated_time_remaining",
                )
            },
        ),
        (
            "Timestamps",
            {
                "fields": ("created_at", "started_at", "completed_at", "updated_at"),
                "classes": ("collapse",),
            },
        ),
        (
            "Error Information",
            {"fields": ("error_message",), "classes": ("collapse",)},
        ),
    )

    def progress_display(self, obj):
        """Display progress as percentage"""
        return f"{obj.progress_percentage}% ({obj.processed_items}/{obj.total_items})"

    progress_display.short_description = "Progress"
