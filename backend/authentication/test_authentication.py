"""
Tests for authentication endpoints and OAuth flow
"""
import pytest
from django.urls import reverse
from rest_framework import status
from authentication.models import OAuthState


@pytest.mark.django_db
class TestRedditOAuthFlow:
    """Test the complete Reddit OAuth flow"""

    def test_reddit_login_creates_state(self, api_client):
        """Test that login endpoint creates OAuth state"""
        url = reverse('authentication:reddit-login')
        response = api_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert 'auth_url' in response.data
        assert 'state' in response.data

        # Verify state was saved in database
        state = response.data['state']
        assert OAuthState.objects.filter(state=state).exists()

    def test_reddit_login_url_contains_required_params(self, api_client):
        """Test that OAuth URL has correct parameters"""
        url = reverse('authentication:reddit-login')
        response = api_client.get(url)

        auth_url = response.data['auth_url']
        assert 'client_id=' in auth_url
        assert 'redirect_uri=' in auth_url
        assert 'scope=' in auth_url
        assert 'state=' in auth_url
        assert 'duration=permanent' in auth_url

    def test_callback_rejects_invalid_state(self, api_client):
        """Test that callback rejects invalid OAuth state"""
        url = reverse('authentication:reddit-callback')
        response = api_client.get(url, {
            'code': 'test_code',
            'state': 'invalid_state'
        })

        # Should redirect to frontend with error
        assert response.status_code == status.HTTP_302_FOUND
        assert 'error=invalid_state' in response.url


@pytest.mark.django_db
class TestUserProfile:
    """Test user profile endpoint"""

    def test_unauthenticated_user_cannot_access_profile(self, api_client):
        """Test that profile requires authentication"""
        url = reverse('authentication:user-profile')
        response = api_client.get(url)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_authenticated_user_can_access_profile(self, authenticated_client, user):
        """Test that authenticated user can access their profile"""
        url = reverse('authentication:user-profile')
        response = authenticated_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data['username'] == user.username
        assert response.data['email'] == user.email

    def test_profile_includes_reddit_auth_status(self, api_client, reddit_user):
        """Test that profile includes Reddit authentication info"""
        # Authenticate with reddit_user
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(reddit_user)
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')

        url = reverse('authentication:user-profile')
        response = api_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data['has_reddit_auth'] is True
        assert response.data['reddit_id'] == 'test_reddit_id_123'
        assert 'reddit_token_expires_at' in response.data


@pytest.mark.django_db
class TestJWTTokenRefresh:
    """Test JWT token refresh functionality"""

    def test_token_refresh_returns_new_tokens(self, api_client, user):
        """Test that refresh endpoint returns new tokens"""
        from rest_framework_simplejwt.tokens import RefreshToken

        refresh = RefreshToken.for_user(user)
        url = reverse('token_refresh')

        response = api_client.post(url, {
            'refresh': str(refresh)
        })

        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data  # Token rotation

        # Old refresh token should be blacklisted
        # Trying to use it again should fail
        response2 = api_client.post(url, {
            'refresh': str(refresh)
        })
        assert response2.status_code == status.HTTP_401_UNAUTHORIZED

    def test_token_refresh_with_invalid_token(self, api_client):
        """Test that invalid refresh token is rejected"""
        url = reverse('token_refresh')

        response = api_client.post(url, {
            'refresh': 'invalid_token'
        })

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
