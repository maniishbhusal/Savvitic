"""
Pytest configuration and fixtures for backend tests
"""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from datetime import timedelta
from django.utils import timezone

User = get_user_model()


@pytest.fixture
def api_client():
    """Provide an API client for testing"""
    return APIClient()


@pytest.fixture
def create_user():
    """Factory fixture for creating users"""
    def _create_user(username="testuser", **kwargs):
        defaults = {
            'email': f'{username}@test.com',
        }
        defaults.update(kwargs)
        password = defaults.pop('password', 'testpass123')
        user = User.objects.create(**defaults)
        user.set_password(password)
        user.save()
        return user
    return _create_user


@pytest.fixture
def user(create_user):
    """Create a basic user"""
    return create_user()


@pytest.fixture
def reddit_user(create_user):
    """Create a user with Reddit authentication"""
    return create_user(
        username='reddit_user',
        reddit_id='test_reddit_id_123',
        reddit_access_token='test_access_token',
        reddit_refresh_token='test_refresh_token',
        reddit_token_expires_at=timezone.now() + timedelta(hours=1)
    )


@pytest.fixture
def authenticated_client(api_client, user):
    """Provide an authenticated API client"""
    from rest_framework_simplejwt.tokens import RefreshToken
    refresh = RefreshToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client
