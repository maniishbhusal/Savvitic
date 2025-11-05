from django.urls import path
from .views import (
    RedditLoginView,
    RedditCallbackView,
    UserProfileView,
    LogoutView,
    RefreshRedditTokenView,
    RedditTokenStatusView
)

app_name = 'authentication'

urlpatterns = [
    path('reddit/login/', RedditLoginView.as_view(), name='reddit-login'),
    path('reddit/callback/', RedditCallbackView.as_view(), name='reddit-callback'),
    path('reddit/refresh/', RefreshRedditTokenView.as_view(), name='reddit-refresh'),
    path('reddit/status/', RedditTokenStatusView.as_view(), name='reddit-status'),
    path('profile/', UserProfileView.as_view(), name='user-profile'),
    path('logout/', LogoutView.as_view(), name='logout'),
]