from django.contrib import admin
from .models import Tag


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    """Admin interface for Tag model"""
    list_display = ('name', 'user', 'color', 'post_count', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('name', 'user__username')
    readonly_fields = ('created_at',)
    ordering = ('user', 'name')

    def post_count(self, obj):
        """Display number of posts with this tag"""
        return obj.posts.count()
    post_count.short_description = 'Posts'
