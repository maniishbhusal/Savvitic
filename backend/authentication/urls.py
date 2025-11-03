from django.urls import path
from .views import RedditLoginView, RedditCallbackView, UserProfileView

urlpatterns = [
    path('reddit/login/', RedditLoginView.as_view(), name='reddit-login'),
    path('reddit/callback/', RedditCallbackView.as_view(), name='reddit-callback'),
    path('profile/', UserProfileView.as_view(), name='user-profile'),
]