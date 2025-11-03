from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth import get_user_model

User = get_user_model()


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin configuration for custom User model"""
    
    list_display = [
        'username', 
        'email', 
        'reddit_id', 
        'has_reddit_auth',
        'is_staff',
        'created_at'
    ]
    list_filter = ['is_staff', 'is_superuser', 'is_active', 'created_at']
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
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at', 'has_reddit_auth']
    
    def has_reddit_auth(self, obj):
        return obj.has_reddit_auth
    has_reddit_auth.boolean = True
    has_reddit_auth.short_description = 'Has Reddit Auth'