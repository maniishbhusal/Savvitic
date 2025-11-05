"""
Comprehensive tests for Reddit token refresh functionality including:
- Automatic token refresh
- Manual token refresh endpoint
- Token expiration checking
- Error handling
"""
import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from datetime import timedelta
from unittest.mock import Mock

User = get_user_model()


@pytest.mark.django_db
class TestUserRedditTokenProperties:
    """Test User model Reddit token properties"""

    def test_has_reddit_auth_with_valid_tokens(self, user_with_reddit):
        """Test has_reddit_auth returns True for user with Reddit tokens"""
        assert user_with_reddit.has_reddit_auth is True

    def test_has_reddit_auth_without_tokens(self, user):
        """Test has_reddit_auth returns False for user without Reddit tokens"""
        assert user.has_reddit_auth is False

    def test_is_reddit_token_expired_with_expired_token(self, user_with_expired_reddit_token):
        """Test is_reddit_token_expired returns True for expired token"""
        assert user_with_expired_reddit_token.is_reddit_token_expired is True

    def test_is_reddit_token_expired_with_valid_token(self, user_with_reddit):
        """Test is_reddit_token_expired returns False for valid token"""
        assert user_with_reddit.is_reddit_token_expired is False

    def test_needs_reddit_token_refresh_with_expired_token(self, user_with_expired_reddit_token):
        """Test needs_reddit_token_refresh returns True for expired token"""
        assert user_with_expired_reddit_token.needs_reddit_token_refresh is True

    def test_needs_reddit_token_refresh_within_buffer(self, user_with_reddit):
        """Test needs_reddit_token_refresh returns True when within 5-min buffer"""
        # Set expiration to 3 minutes from now (within 5-min buffer)
        user_with_reddit.reddit_token_expires_at = timezone.now() + timedelta(minutes=3)
        user_with_reddit.save()

        assert user_with_reddit.needs_reddit_token_refresh is True

    def test_needs_reddit_token_refresh_outside_buffer(self, user_with_reddit):
        """Test needs_reddit_token_refresh returns False when outside buffer"""
        # Set expiration to 10 minutes from now (outside 5-min buffer)
        user_with_reddit.reddit_token_expires_at = timezone.now() + timedelta(minutes=10)
        user_with_reddit.save()

        assert user_with_reddit.needs_reddit_token_refresh is False


@pytest.mark.django_db
class TestUserRefreshRedditToken:
    """Test User model refresh_reddit_token method"""

    def test_refresh_reddit_token_success(self, user_with_expired_reddit_token, mocker):
        """Test successful Reddit token refresh"""
        # Mock Reddit API response
        mock_response = Mock()
        mock_response.json.return_value = {
            'access_token': 'new_access_token_789',
            'expires_in': 3600
        }
        mock_response.raise_for_status = Mock()

        mocker.patch('requests.post', return_value=mock_response)

        old_token = user_with_expired_reddit_token.reddit_access_token
        old_expiry = user_with_expired_reddit_token.reddit_token_expires_at

        # Refresh token
        token_data = user_with_expired_reddit_token.refresh_reddit_token()

        # Verify new token was saved
        user_with_expired_reddit_token.refresh_from_db()
        assert user_with_expired_reddit_token.reddit_access_token == 'new_access_token_789'
        assert user_with_expired_reddit_token.reddit_access_token != old_token
        assert user_with_expired_reddit_token.reddit_token_expires_at > old_expiry

        # Verify return data
        assert token_data['access_token'] == 'new_access_token_789'
        assert token_data['expires_in'] == 3600
        assert 'expires_at' in token_data

    def test_refresh_reddit_token_without_refresh_token(self, user):
        """Test refresh fails when user has no refresh token"""
        with pytest.raises(ValueError, match='No refresh token available'):
            user.refresh_reddit_token()

    def test_refresh_reddit_token_api_failure(self, user_with_expired_reddit_token, mocker):
        """Test refresh handles Reddit API failures"""
        # Mock Reddit API to raise RequestException
        from requests.exceptions import RequestException
        mock_post = mocker.patch('authentication.models.requests.post')
        mock_post.side_effect = RequestException('Reddit API error')

        with pytest.raises(ValueError, match='Failed to refresh Reddit token'):
            user_with_expired_reddit_token.refresh_reddit_token()

    def test_refresh_reddit_token_invalid_response(self, user_with_expired_reddit_token, mocker):
        """Test refresh handles invalid API response"""
        # Mock Reddit API with invalid response (no access_token)
        mock_response = Mock()
        mock_response.json.return_value = {'expires_in': 3600}  # Missing access_token
        mock_response.raise_for_status = Mock()

        mocker.patch('requests.post', return_value=mock_response)

        with pytest.raises(ValueError, match='No access token in response'):
            user_with_expired_reddit_token.refresh_reddit_token()


@pytest.mark.django_db
class TestRefreshRedditTokenView:
    """Test manual Reddit token refresh API endpoint"""

    def test_refresh_reddit_token_endpoint_success(self, authenticated_reddit_client, user_with_reddit, mocker):
        """Test successful manual token refresh via API"""
        # Set token to need refresh
        user_with_reddit.reddit_token_expires_at = timezone.now() + timedelta(minutes=2)
        user_with_reddit.save()

        # Mock Reddit API
        mock_response = Mock()
        mock_response.json.return_value = {
            'access_token': 'manually_refreshed_token',
            'expires_in': 3600
        }
        mock_response.raise_for_status = Mock()
        mocker.patch('requests.post', return_value=mock_response)

        response = authenticated_reddit_client.post('/api/auth/reddit/refresh/')

        assert response.status_code == status.HTTP_200_OK
        assert response.data['message'] == 'Reddit token refreshed successfully'
        assert 'expires_at' in response.data
        assert 'expires_in' in response.data

    def test_refresh_reddit_token_without_reddit_auth(self, authenticated_client):
        """Test refresh fails for user without Reddit authentication"""
        response = authenticated_client.post('/api/auth/reddit/refresh/')

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'error' in response.data
        assert 'code' in response.data
        assert response.data['code'] == 'NO_REDDIT_AUTH'

    def test_refresh_reddit_token_unauthenticated(self, api_client):
        """Test refresh endpoint requires authentication"""
        response = api_client.post('/api/auth/reddit/refresh/')

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestRedditTokenStatusView:
    """Test Reddit token status checking and auto-refresh"""

    def test_status_with_valid_token(self, authenticated_reddit_client, user_with_reddit):
        """Test status endpoint with valid non-expired token"""
        # Ensure token doesn't need refresh
        user_with_reddit.reddit_token_expires_at = timezone.now() + timedelta(hours=1)
        user_with_reddit.save()

        response = authenticated_reddit_client.get('/api/auth/reddit/status/')

        assert response.status_code == status.HTTP_200_OK
        assert response.data['authenticated'] is True
        assert response.data['token_refreshed'] is False
        assert response.data['is_expired'] is False

    def test_status_auto_refreshes_expiring_token(self, authenticated_reddit_client, user_with_reddit, mocker):
        """Test status endpoint auto-refreshes token when needed"""
        # Set token to need refresh (within 5-min buffer)
        user_with_reddit.reddit_token_expires_at = timezone.now() + timedelta(minutes=3)
        user_with_reddit.save()

        # Mock Reddit API
        mock_response = Mock()
        mock_response.json.return_value = {
            'access_token': 'auto_refreshed_token',
            'expires_in': 3600
        }
        mock_response.raise_for_status = Mock()
        mocker.patch('requests.post', return_value=mock_response)

        response = authenticated_reddit_client.get('/api/auth/reddit/status/')

        assert response.status_code == status.HTTP_200_OK
        assert response.data['authenticated'] is True
        assert response.data['token_refreshed'] is True
        assert 'Token automatically refreshed' in response.data['message']

        # Verify token was actually refreshed
        user_with_reddit.refresh_from_db()
        assert user_with_reddit.reddit_access_token == 'auto_refreshed_token'

    def test_status_without_reddit_auth(self, authenticated_client):
        """Test status endpoint for user without Reddit auth"""
        response = authenticated_client.get('/api/auth/reddit/status/')

        assert response.status_code == status.HTTP_200_OK
        assert response.data['authenticated'] is False
        assert 'No Reddit authentication found' in response.data['message']

    def test_status_refresh_failure(self, authenticated_reddit_client, user_with_reddit, mocker):
        """Test status endpoint handles refresh failures"""
        # Set token to need refresh
        user_with_reddit.reddit_token_expires_at = timezone.now() + timedelta(minutes=2)
        user_with_reddit.save()

        # Mock Reddit API to fail
        mock_post = mocker.patch('requests.post')
        mock_post.side_effect = Exception('Reddit API error')

        response = authenticated_reddit_client.get('/api/auth/reddit/status/')

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['authenticated'] is False
        assert 'error' in response.data


@pytest.mark.django_db
class TestEnsureRedditTokenUtilities:
    """Test utility functions and decorators for Reddit token management"""

    def test_get_valid_reddit_token_helper(self, user_with_reddit, mocker):
        """Test get_valid_reddit_token helper function"""
        from authentication.utils import get_valid_reddit_token

        # Set token to need refresh
        user_with_reddit.reddit_token_expires_at = timezone.now() + timedelta(minutes=2)
        user_with_reddit.save()

        # Mock Reddit API
        mock_response = Mock()
        mock_response.json.return_value = {
            'access_token': 'helper_refreshed_token',
            'expires_in': 3600
        }
        mock_response.raise_for_status = Mock()
        mocker.patch('requests.post', return_value=mock_response)

        token = get_valid_reddit_token(user_with_reddit)

        assert token == 'helper_refreshed_token'

    def test_get_valid_reddit_token_without_auth(self, user):
        """Test get_valid_reddit_token raises error for user without Reddit auth"""
        from authentication.utils import get_valid_reddit_token

        with pytest.raises(ValueError, match="doesn't have Reddit authentication"):
            get_valid_reddit_token(user)
