"""
URL patterns for tags app.
"""

from django.urls import path
from .views import (
    TagListCreateView,
    TagDetailView,
    PostTagsView,
    TagSuggestionsView,
)

urlpatterns = [
    # Tag CRUD operations
    path('', TagListCreateView.as_view(), name='tag-list-create'),
    path('<int:tag_id>/', TagDetailView.as_view(), name='tag-detail'),

    # Tag suggestions (autocomplete)
    path('suggestions/', TagSuggestionsView.as_view(), name='tag-suggestions'),

    # Post-tag associations (handled via posts URLs)
    # These are defined here for completeness but will be included in posts URLs
]
