from django.contrib import admin
from .models import Reminder


@admin.register(Reminder)
class ReminderAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "user",
        "post_title",
        "reminder_date",
        "is_triggered",
        "is_read",
        "email_sent_at",
        "created_at",
    ]
    list_filter = ["is_triggered", "is_read", "created_at", "reminder_date"]
    search_fields = ["user__username", "post__title", "message"]
    readonly_fields = [
        "triggered_at",
        "read_at",
        "email_sent_at",
        "created_at",
        "updated_at",
    ]
    date_hierarchy = "reminder_date"
    ordering = ["-created_at"]

    def post_title(self, obj):
        """Display post title (truncated to 50 chars)"""
        return obj.post.title[:50] if obj.post else "N/A"

    post_title.short_description = "Post"

    fieldsets = (
        (
            "Basic Information",
            {
                "fields": ("user", "post", "reminder_date", "message")
            },
        ),
        (
            "Status",
            {
                "fields": (
                    "is_triggered",
                    "is_read",
                    "is_snoozed",
                )
            },
        ),
        (
            "Timestamps",
            {
                "fields": (
                    "triggered_at",
                    "read_at",
                    "email_sent_at",
                    "created_at",
                    "updated_at",
                ),
                "classes": ("collapse",),
            },
        ),
    )
