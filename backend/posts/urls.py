"""
URL configuration for posts app.
"""

from django.urls import path
from .views import (
    PostsListView,
    PostDetailView,
    PostSearchView,
    ImportPostsView,
    ImportStatusView,
)
from tags.views import PostTagsView

app_name = "posts"

urlpatterns = [
    # Posts CRUD
    path("", PostsListView.as_view(), name="posts-list"),
    path("<int:post_id>/", PostDetailView.as_view(), name="post-detail"),
    # Search
    path("search/", PostSearchView.as_view(), name="post-search"),
    # Import
    path("import/", ImportPostsView.as_view(), name="import-posts"),
    path("import/status/", ImportStatusView.as_view(), name="import-status"),
    # Post-Tag associations
    path("<int:post_id>/tags/", PostTagsView.as_view(), name="post-tags"),
    path("<int:post_id>/tags/<int:tag_id>/", PostTagsView.as_view(), name="post-tag-remove"),
]
