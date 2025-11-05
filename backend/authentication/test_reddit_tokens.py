"""
Tests for Reddit token management
"""
import pytest
from django.utils import timezone
from datetime import timedelta
from unittest.mock import patch, Mock
from django.urls import reverse
from rest_framework import status


@pytest.mark.django_db
class TestRedditTokenProperties:
    """Test User model Reddit token properties"""

    def test_has_reddit_auth_returns_true_with_tokens(self, reddit_user):
        """Test has_reddit_auth with valid tokens"""
        assert reddit_user.has_reddit_auth is True

    def test_has_reddit_auth_returns_false_without_tokens(self, user):
        """Test has_reddit_auth without tokens"""
        assert user.has_reddit_auth is False

    def test_is_reddit_token_expired_with_expired_token(self, reddit_user):
        """Test token expiration detection"""
        reddit_user.reddit_token_expires_at = timezone.now() - timedelta(hours=1)
        reddit_user.save()

        assert reddit_user.is_reddit_token_expired is True

    def test_is_reddit_token_expired_with_valid_token(self, reddit_user):
        """Test valid token detection"""
        reddit_user.reddit_token_expires_at = timezone.now() + timedelta(hours=1)
        reddit_user.save()

        assert reddit_user.is_reddit_token_expired is False

    def test_needs_reddit_token_refresh_with_expiring_token(self, reddit_user):
        """Test refresh need with token expiring in 3 minutes"""
        reddit_user.reddit_token_expires_at = timezone.now() + timedelta(minutes=3)
        reddit_user.save()

        # Should need refresh (5-minute buffer)
        assert reddit_user.needs_reddit_token_refresh is True

    def test_needs_reddit_token_refresh_with_fresh_token(self, reddit_user):
        """Test no refresh needed with fresh token"""
        reddit_user.reddit_token_expires_at = timezone.now() + timedelta(hours=1)
        reddit_user.save()

        assert reddit_user.needs_reddit_token_refresh is False


@pytest.mark.django_db
class TestRedditTokenRefresh:
    """Test Reddit token refresh functionality"""

    @patch('authentication.models.requests.post')
    def test_refresh_reddit_token_success(self, mock_post, reddit_user):
        """Test successful Reddit token refresh"""
        # Mock Reddit API response
        mock_response = Mock()
        mock_response.json.return_value = {
            'access_token': 'new_access_token',
            'expires_in': 3600
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response

        old_expiration = reddit_user.reddit_token_expires_at

        # Refresh token
        result = reddit_user.refresh_reddit_token()

        # Verify new token was saved
        reddit_user.refresh_from_db()
        assert reddit_user.reddit_access_token == 'new_access_token'
        assert result['access_token'] == 'new_access_token'
        assert result['expires_in'] == 3600
        assert reddit_user.reddit_token_expires_at > old_expiration

    @patch('authentication.models.requests.post')
    def test_refresh_reddit_token_failure(self, mock_post, reddit_user):
        """Test Reddit token refresh failure"""
        # Mock Reddit API error
        mock_post.side_effect = Exception("Reddit API error")

        # Should raise ValueError
        with pytest.raises(ValueError, match="Failed to refresh Reddit token"):
            reddit_user.refresh_reddit_token()

    def test_refresh_reddit_token_without_refresh_token(self, user):
        """Test refresh fails without refresh token"""
        with pytest.raises(ValueError, match="No refresh token available"):
            user.refresh_reddit_token()


@pytest.mark.django_db
class TestRedditTokenEndpoints:
    """Test Reddit token API endpoints"""

    def test_token_status_endpoint_without_reddit_auth(self, authenticated_client):
        """Test Reddit token status for user without Reddit auth"""
        url = reverse('authentication:reddit-status')
        response = authenticated_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data['authenticated'] is False
        assert 'message' in response.data

    def test_token_status_endpoint_with_reddit_auth(self, api_client, reddit_user):
        """Test Reddit token status endpoint with Reddit auth"""
        # Authenticate with reddit_user
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(reddit_user)
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')

        url = reverse('authentication:reddit-status')
        response = api_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data['authenticated'] is True
        assert 'expires_at' in response.data

    @patch('authentication.models.requests.post')
    def test_manual_refresh_endpoint(self, mock_post, api_client, reddit_user):
        """Test manual Reddit token refresh endpoint"""
        # Mock Reddit API response
        mock_response = Mock()
        mock_response.json.return_value = {
            'access_token': 'new_token',
            'expires_in': 3600
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response

        # Authenticate with reddit_user
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(reddit_user)
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')

        url = reverse('authentication:reddit-refresh')
        response = api_client.post(url)

        assert response.status_code == status.HTTP_200_OK
        assert 'message' in response.data
        assert 'expires_at' in response.data

    def test_manual_refresh_without_reddit_auth(self, authenticated_client):
        """Test manual refresh fails without Reddit auth"""
        url = reverse('authentication:reddit-refresh')
        response = authenticated_client.post(url)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'error' in response.data
