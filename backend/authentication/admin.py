from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth import get_user_model
from .models import OAuthState

User = get_user_model()


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin configuration for custom User model"""
    
    list_display = [
        'username',
        'email',
        'reddit_id',
        'email_verified',
        'email_collection_completed',
        'email_notifications_enabled',
        'has_reddit_auth',
        'is_staff',
        'created_at'
    ]
    list_filter = ['is_staff', 'is_superuser', 'is_active', 'email_notifications_enabled', 'created_at']
    search_fields = ['username', 'email', 'reddit_id']
    ordering = ['-created_at']
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Reddit OAuth', {
            'fields': (
                'reddit_id',
                'reddit_access_token',
                'reddit_refresh_token',
                'reddit_token_expires_at',
            )
        }),
        ('Email & Notifications', {
            'fields': (
                'email_collection_completed',
                'email_verified',
                'email_notifications_enabled',
                'email_verification_token',
                'email_verification_sent_at',
            )
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at', 'has_reddit_auth']
    
    def has_reddit_auth(self, obj):
        return obj.has_reddit_auth
    has_reddit_auth.boolean = True
    has_reddit_auth.short_description = 'Has Reddit Auth'


@admin.register(OAuthState)
class OAuthStateAdmin(admin.ModelAdmin):
    """Admin configuration for OAuthState model"""
    
    list_display = ['state_preview', 'used', 'created_at', 'expires_at', 'is_expired']
    list_filter = ['used', 'created_at', 'expires_at']
    search_fields = ['state']
    ordering = ['-created_at']
    readonly_fields = ['state', 'created_at', 'expires_at', 'is_expired']
    
    def state_preview(self, obj):
        return f"{obj.state[:20]}..."
    state_preview.short_description = 'State'
    
    def is_expired(self, obj):
        from django.utils import timezone
        return obj.expires_at < timezone.now()
    is_expired.boolean = True
    is_expired.short_description = 'Expired'
    
    actions = ['cleanup_expired_states']
    
    def cleanup_expired_states(self, request, queryset):
        count = OAuthState.cleanup_expired()
        self.message_user(request, f"Cleaned up {count} expired states.")
    cleanup_expired_states.short_description = "Clean up expired states"