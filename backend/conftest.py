"""
Pytest configuration and shared fixtures for the entire test suite
"""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from authentication.models import OAuthState

User = get_user_model()


@pytest.fixture
def api_client():
    """
    Provides an unauthenticated DRF API client for testing
    """
    return APIClient()


@pytest.fixture
def user(db):
    """
    Creates and returns a basic user with verified email
    """
    user = User.objects.create_user(
        username='testuser',
        email='testuser@example.com',
        password='testpass123'
    )
    # Set email as verified and collection completed for testing
    user.email_verified = True
    user.email_collection_completed = True
    user.save(update_fields=['email_verified', 'email_collection_completed'])
    return user


@pytest.fixture
def user_with_reddit(db):
    """
    Creates and returns a user with Reddit authentication and verified email
    """
    from django.utils import timezone
    from datetime import timedelta

    user = User.objects.create_user(
        username='reddit_user',
        email='reddit_user@example.com',
        password='testpass123',
        reddit_id='reddit123',
        reddit_access_token='reddit_access_token_123',
        reddit_refresh_token='reddit_refresh_token_123',
        reddit_token_expires_at=timezone.now() + timedelta(hours=1)
    )
    # Set email as verified and collection completed for testing
    user.email_verified = True
    user.email_collection_completed = True
    user.save(update_fields=['email_verified', 'email_collection_completed'])
    return user


@pytest.fixture
def user_with_expired_reddit_token(db):
    """
    Creates and returns a user with an expired Reddit token and verified email
    """
    from django.utils import timezone
    from datetime import timedelta

    user = User.objects.create_user(
        username='expired_reddit_user',
        email='expired@example.com',
        password='testpass123',
        reddit_id='reddit_expired_123',
        reddit_access_token='old_reddit_token',
        reddit_refresh_token='reddit_refresh_token_456',
        reddit_token_expires_at=timezone.now() - timedelta(hours=1)
    )
    # Set email as verified and collection completed for testing
    user.email_verified = True
    user.email_collection_completed = True
    user.save(update_fields=['email_verified', 'email_collection_completed'])
    return user


@pytest.fixture
def authenticated_client(api_client, user):
    """
    Provides an API client authenticated with JWT token for a basic user
    """
    refresh = RefreshToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(refresh.access_token)}')
    return api_client


@pytest.fixture
def authenticated_reddit_client(api_client, user_with_reddit):
    """
    Provides an API client authenticated with JWT token for a user with Reddit auth
    """
    refresh = RefreshToken.for_user(user_with_reddit)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(refresh.access_token)}')
    return api_client


@pytest.fixture
def oauth_state(db):
    """
    Creates and returns a valid OAuth state for testing
    """
    return OAuthState.create_state()


@pytest.fixture
def saved_post(db, user):
    """
    Creates and returns a SavedPost for testing
    """
    from posts.models import SavedPost
    from django.utils import timezone

    return SavedPost.objects.create(
        user=user,
        reddit_post_id='test_post_123',
        title='Test Post Title',
        content='Test post content for testing',
        author='test_author',
        subreddit='test_subreddit',
        post_type='text',
        url='https://reddit.com/r/test/comments/123',
        score=100,
        num_comments=50,
        reddit_created_at=timezone.now(),
    )


@pytest.fixture
def mock_reddit_api(mocker):
    """
    Mocks Reddit API responses for testing OAuth flow
    """
    # Mock token exchange response
    token_response = mocker.Mock()
    token_response.json.return_value = {
        'access_token': 'new_reddit_access_token',
        'refresh_token': 'new_reddit_refresh_token',
        'expires_in': 3600
    }
    token_response.raise_for_status = mocker.Mock()

    # Mock user info response
    user_response = mocker.Mock()
    user_response.json.return_value = {
        'name': 'reddit_test_user',
        'id': 'reddit_id_123'
    }
    user_response.raise_for_status = mocker.Mock()

    # Mock requests.post and requests.get
    mock_post = mocker.patch('authentication.views.requests.post', return_value=token_response)
    mock_get = mocker.patch('authentication.views.requests.get', return_value=user_response)

    return {
        'post': mock_post,
        'get': mock_get,
        'token_response': token_response,
        'user_response': user_response
    }
