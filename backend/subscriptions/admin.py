"""Admin configuration for subscriptions app."""

from django.contrib import admin
from .models import UserSubscription


@admin.register(UserSubscription)
class UserSubscriptionAdmin(admin.ModelAdmin):
    """Admin interface for UserSubscription model."""

    list_display = [
        'user',
        'tier',
        'posts_count',
        'posts_limit',
        'reminders_count',
        'reminders_limit',
        'subscription_status',
        'created_at',
    ]
    list_filter = ['tier', 'subscription_status', 'created_at']
    search_fields = ['user__username', 'user__email', 'dodo_customer_id']
    readonly_fields = ['created_at', 'updated_at']

    fieldsets = (
        ('User Information', {
            'fields': ('user',)
        }),
        ('Subscription Details', {
            'fields': (
                'tier',
                'subscription_status',
                'cancel_at_period_end',
            )
        }),
        ('Usage Limits', {
            'fields': (
                ('posts_count', 'posts_limit'),
                ('reminders_count', 'reminders_limit'),
            )
        }),
        ('DodoPayments', {
            'fields': (
                'dodo_customer_id',
                'dodo_subscription_id',
                'current_period_start',
                'current_period_end',
            ),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def has_delete_permission(self, request, obj=None):
        """Prevent deletion of subscriptions from admin."""
        return False
