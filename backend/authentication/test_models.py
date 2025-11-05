"""
Tests for authentication models
"""
import pytest
from django.contrib.auth import get_user_model
from authentication.models import OAuthState
from django.utils import timezone
from datetime import timedelta

User = get_user_model()


@pytest.mark.django_db
class TestUserModel:
    """Test custom User model"""

    def test_create_user(self):
        """Test creating a basic user"""
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

        assert user.username == 'testuser'
        assert user.email == 'test@example.com'
        assert user.check_password('testpass123')
        assert user.is_active
        assert not user.is_staff

    def test_create_user_with_reddit_auth(self):
        """Test creating user with Reddit OAuth data"""
        user = User.objects.create(
            username='reddituser',
            email='reddit@example.com',
            reddit_id='reddit123',
            reddit_access_token='access_token',
            reddit_refresh_token='refresh_token',
            reddit_token_expires_at=timezone.now() + timedelta(hours=1)
        )

        assert user.reddit_id == 'reddit123'
        assert user.has_reddit_auth is True

    def test_user_string_representation(self, user):
        """Test user __str__ method"""
        assert str(user) == user.username


@pytest.mark.django_db
class TestOAuthState:
    """Test OAuth state model"""

    def test_create_state(self):
        """Test creating OAuth state"""
        state = OAuthState.create_state()

        assert state.state
        assert len(state.state) > 20  # Should be reasonably long
        assert state.expires_at > timezone.now()
        assert not state.used

    def test_validate_state_success(self):
        """Test validating a valid state"""
        state = OAuthState.create_state()

        is_valid = OAuthState.validate_state(state.state)

        assert is_valid is True

        # State should be marked as used
        state.refresh_from_db()
        assert state.used is True

    def test_validate_state_already_used(self):
        """Test that used states are rejected"""
        state = OAuthState.create_state()

        # Use once
        OAuthState.validate_state(state.state)

        # Try to use again - should fail
        is_valid = OAuthState.validate_state(state.state)
        assert is_valid is False

    def test_validate_invalid_state(self):
        """Test that invalid states are rejected"""
        is_valid = OAuthState.validate_state('nonexistent_state')
        assert is_valid is False

    def test_validate_expired_state(self):
        """Test that expired states are rejected"""
        state = OAuthState.create_state()
        state.expires_at = timezone.now() - timedelta(minutes=1)
        state.save()

        is_valid = OAuthState.validate_state(state.state)
        assert is_valid is False

    def test_cleanup_expired_states(self):
        """Test cleanup of expired states"""
        # Create expired state
        expired_state = OAuthState.create_state()
        expired_state.expires_at = timezone.now() - timedelta(minutes=1)
        expired_state.save()

        # Create valid state
        valid_state = OAuthState.create_state()

        # Cleanup
        OAuthState.cleanup_expired()

        # Expired should be deleted, valid should remain
        assert not OAuthState.objects.filter(id=expired_state.id).exists()
        assert OAuthState.objects.filter(id=valid_state.id).exists()

    def test_state_string_representation(self):
        """Test OAuthState __str__ method"""
        state = OAuthState.create_state()
        string_repr = str(state)

        assert 'State' in string_repr
        assert state.state[:10] in string_repr
        assert 'used' in string_repr.lower()
