"""
Comprehensive tests for Reddit OAuth flow including:
- OAuth initiation
- OAuth callback handling
- State validation (CSRF protection)
- Token exchange
- User creation/update
"""
import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from authentication.models import OAuthState
from datetime import timedelta
from unittest.mock import Mock

User = get_user_model()


@pytest.mark.django_db
class TestRedditLoginView:
    """Test Reddit OAuth login initiation"""

    def test_login_returns_auth_url(self, api_client):
        """Test that login endpoint returns Reddit OAuth URL"""
        response = api_client.get('/api/auth/reddit/login/')

        assert response.status_code == status.HTTP_200_OK
        assert 'auth_url' in response.data
        assert 'state' in response.data

        # Verify auth URL contains required parameters
        auth_url = response.data['auth_url']
        assert settings.REDDIT_CLIENT_ID in auth_url
        assert 'response_type=code' in auth_url
        assert 'duration=permanent' in auth_url
        assert 'scope=identity history read save' in auth_url.replace('%20', ' ')

    def test_login_creates_oauth_state(self, api_client):
        """Test that login creates OAuth state in database"""
        initial_count = OAuthState.objects.count()

        response = api_client.get('/api/auth/reddit/login/')

        assert response.status_code == status.HTTP_200_OK
        assert OAuthState.objects.count() == initial_count + 1

        # Verify state exists in database
        state = response.data['state']
        oauth_state = OAuthState.objects.get(state=state)
        assert oauth_state.used is False
        assert oauth_state.expires_at > timezone.now()

    def test_login_cleans_up_expired_states(self, api_client, db):
        """Test that login cleans up expired OAuth states"""
        # Create an expired state
        expired_state = OAuthState.objects.create(
            state='expired_state_123',
            expires_at=timezone.now() - timedelta(minutes=20)
        )

        initial_count = OAuthState.objects.count()

        # Make login request
        response = api_client.get('/api/auth/reddit/login/')

        assert response.status_code == status.HTTP_200_OK
        # Should have cleaned up expired state
        assert not OAuthState.objects.filter(pk=expired_state.pk).exists()


@pytest.mark.django_db
class TestRedditCallbackView:
    """Test Reddit OAuth callback handling"""

    def test_callback_with_valid_code_creates_user(self, api_client, oauth_state, mock_reddit_api, mocker):
        """Test successful OAuth callback creates new user and redirects to email collection"""
        # Mock timezone for consistent testing
        mock_now = timezone.now()
        mocker.patch('django.utils.timezone.now', return_value=mock_now)

        code = 'valid_auth_code_123'
        state = oauth_state.state

        response = api_client.get(
            f'/api/auth/reddit/callback/?code={code}&state={state}',
            follow=False
        )

        # New users should redirect to email-collection page (not /auth/callback)
        assert response.status_code == status.HTTP_302_FOUND
        assert '/email-collection?' in response.url
        assert 'access_token=' in response.url
        assert 'refresh_token=' in response.url
        assert 'expires_at=' in response.url

        # Verify user was created in database with empty email
        user = User.objects.get(reddit_id='reddit_id_123')
        assert user.username == 'reddit_test_user'
        assert user.reddit_access_token == 'new_reddit_access_token'
        assert user.reddit_refresh_token == 'new_reddit_refresh_token'
        assert user.reddit_token_expires_at is not None
        assert user.email == ''  # New user has empty email
        assert user.email_collection_completed is False  # Email not collected yet

        # Verify OAuth state was marked as used
        oauth_state.refresh_from_db()
        assert oauth_state.used is True

    def test_callback_with_existing_user_updates_tokens(self, api_client, oauth_state, mock_reddit_api, user_with_reddit, mocker):
        """Test callback updates tokens for existing user"""
        # Mock Reddit API to return existing user's reddit_id
        mock_reddit_api['user_response'].json.return_value = {
            'name': user_with_reddit.username,
            'id': user_with_reddit.reddit_id
        }

        old_token = user_with_reddit.reddit_access_token

        code = 'valid_auth_code_456'
        state = oauth_state.state

        response = api_client.get(
            f'/api/auth/reddit/callback/?code={code}&state={state}',
            follow=False
        )

        assert response.status_code == status.HTTP_302_FOUND

        # Verify user's tokens were updated
        user_with_reddit.refresh_from_db()
        assert user_with_reddit.reddit_access_token == 'new_reddit_access_token'
        assert user_with_reddit.reddit_access_token != old_token

    def test_callback_with_invalid_state_fails(self, api_client):
        """Test callback with invalid state is rejected (CSRF protection)"""
        code = 'valid_code'
        state = 'invalid_state_does_not_exist'

        response = api_client.get(
            f'/api/auth/reddit/callback/?code={code}&state={state}',
            follow=False
        )

        assert response.status_code == status.HTTP_302_FOUND
        assert 'error=invalid_state' in response.url

    def test_callback_with_expired_state_fails(self, api_client, db):
        """Test callback with expired state is rejected"""
        # Create expired state
        expired_state = OAuthState.objects.create(
            state='expired_state_456',
            expires_at=timezone.now() - timedelta(minutes=15)
        )

        code = 'valid_code'

        response = api_client.get(
            f'/api/auth/reddit/callback/?code={code}&state={expired_state.state}',
            follow=False
        )

        assert response.status_code == status.HTTP_302_FOUND
        assert 'error=invalid_state' in response.url

    def test_callback_with_used_state_fails(self, api_client, oauth_state):
        """Test callback with already-used state fails (replay attack protection)"""
        # Mark state as used
        oauth_state.used = True
        oauth_state.save()

        code = 'valid_code'

        response = api_client.get(
            f'/api/auth/reddit/callback/?code={code}&state={oauth_state.state}',
            follow=False
        )

        assert response.status_code == status.HTTP_302_FOUND
        assert 'error=invalid_state' in response.url

    def test_callback_without_code_fails(self, api_client, oauth_state):
        """Test callback without authorization code fails"""
        response = api_client.get(
            f'/api/auth/reddit/callback/?state={oauth_state.state}',
            follow=False
        )

        assert response.status_code == status.HTTP_302_FOUND
        assert 'error=missing_parameters' in response.url

    def test_callback_with_reddit_error_fails(self, api_client):
        """Test callback with Reddit OAuth error"""
        response = api_client.get(
            '/api/auth/reddit/callback/?error=access_denied',
            follow=False
        )

        assert response.status_code == status.HTTP_302_FOUND
        assert 'error=access_denied' in response.url

    def test_callback_with_reddit_api_failure(self, api_client, oauth_state, mocker):
        """Test callback handles Reddit API failures gracefully"""
        # Mock requests.post to raise an exception
        mock_post = mocker.patch('authentication.views.requests.post')
        mock_post.side_effect = Exception('Reddit API is down')

        code = 'valid_code'
        state = oauth_state.state

        response = api_client.get(
            f'/api/auth/reddit/callback/?code={code}&state={state}',
            follow=False
        )

        assert response.status_code == status.HTTP_302_FOUND
        assert 'error=server_error' in response.url


@pytest.mark.django_db
class TestOAuthStateModel:
    """Test OAuth state model functionality"""

    def test_create_state_generates_secure_token(self, db):
        """Test that create_state generates a secure random token"""
        state1 = OAuthState.create_state()
        state2 = OAuthState.create_state()

        # States should be unique
        assert state1.state != state2.state

        # States should be URL-safe
        assert all(c.isalnum() or c in '-_' for c in state1.state)

        # States should have reasonable length (32 bytes URL-safe = ~43 chars)
        assert len(state1.state) >= 40

    def test_validate_state_success(self, oauth_state):
        """Test successful state validation"""
        assert OAuthState.validate_state(oauth_state.state) is True

        # State should be marked as used
        oauth_state.refresh_from_db()
        assert oauth_state.used is True

    def test_validate_state_fails_for_nonexistent_state(self, db):
        """Test validation fails for non-existent state"""
        assert OAuthState.validate_state('nonexistent_state') is False

    def test_validate_state_fails_for_expired_state(self, db):
        """Test validation fails for expired state"""
        expired_state = OAuthState.objects.create(
            state='expired_test_state',
            expires_at=timezone.now() - timedelta(minutes=20)
        )

        assert OAuthState.validate_state(expired_state.state) is False

    def test_validate_state_fails_for_used_state(self, db):
        """Test validation fails for already-used state"""
        state = OAuthState.create_state()
        state.used = True
        state.save()

        assert OAuthState.validate_state(state.state) is False

    def test_cleanup_expired_removes_old_states(self, db):
        """Test cleanup removes expired states"""
        # Create mix of valid and expired states
        valid_state = OAuthState.create_state()
        expired_state1 = OAuthState.objects.create(
            state='expired1',
            expires_at=timezone.now() - timedelta(hours=1)
        )
        expired_state2 = OAuthState.objects.create(
            state='expired2',
            expires_at=timezone.now() - timedelta(days=1)
        )

        OAuthState.cleanup_expired()

        # Valid state should still exist
        assert OAuthState.objects.filter(pk=valid_state.pk).exists()

        # Expired states should be removed
        assert not OAuthState.objects.filter(pk=expired_state1.pk).exists()
        assert not OAuthState.objects.filter(pk=expired_state2.pk).exists()
