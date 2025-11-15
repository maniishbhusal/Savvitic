"""
Tests for EmailVerificationMiddleware
"""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


@pytest.mark.django_db
class TestEmailVerificationMiddleware:
    """Test that email verification middleware correctly blocks unverified users"""

    def test_unverified_user_cannot_import_posts(self, api_client, user):
        """Unverified users should be blocked from importing posts"""
        # Set user as unverified
        user.email_verified = False
        user.email_collection_completed = True
        user.email = 'test@example.com'
        user.save(update_fields=['email_verified', 'email_collection_completed', 'email'])

        # Authenticate
        refresh = RefreshToken.for_user(user)
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(refresh.access_token)}')

        # Try to import posts
        response = api_client.post('/api/posts/import/')

        # Should be blocked
        assert response.status_code == 403
        assert response.json()['code'] == 'EMAIL_VERIFICATION_REQUIRED'
        assert 'email verification required' in response.json()['error'].lower()

    def test_user_without_email_cannot_import_posts(self, api_client, user):
        """Users who haven't provided email should be blocked from importing"""
        # Set user as email not collected
        user.email_collection_completed = False
        # Email field is required, so we can't set it to None
        # But we can mark collection as incomplete
        user.save(update_fields=['email_collection_completed'])

        # Authenticate
        refresh = RefreshToken.for_user(user)
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(refresh.access_token)}')

        # Try to import posts
        response = api_client.post('/api/posts/import/')

        # Should be blocked
        assert response.status_code == 403
        assert response.json()['code'] == 'EMAIL_COLLECTION_REQUIRED'
        assert 'email' in response.json()['error'].lower()

    def test_verified_user_can_import_posts(self, authenticated_client, user, mock_reddit_api):
        """Verified users should be able to import posts"""
        # User fixture already has email_verified=True and email_collection_completed=True

        # Try to import posts
        response = authenticated_client.post('/api/posts/import/')

        # Should succeed (or fail for other reasons like no Reddit auth, but not 403)
        assert response.status_code != 403

    def test_unverified_user_cannot_create_checkout(self, api_client, user):
        """Unverified users should be blocked from creating checkout sessions"""
        # Set user as unverified
        user.email_verified = False
        user.email_collection_completed = True
        user.email = 'test@example.com'
        user.save(update_fields=['email_verified', 'email_collection_completed', 'email'])

        # Authenticate
        refresh = RefreshToken.for_user(user)
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(refresh.access_token)}')

        # Try to create checkout
        response = api_client.post('/api/subscriptions/create-checkout/')

        # Should be blocked
        assert response.status_code == 403
        assert response.json()['code'] == 'EMAIL_VERIFICATION_REQUIRED'

    def test_unverified_user_can_access_normal_endpoints(self, api_client, user):
        """Unverified users should still be able to access non-protected endpoints"""
        # Set user as unverified
        user.email_verified = False
        user.email_collection_completed = True
        user.email = 'test@example.com'
        user.save(update_fields=['email_verified', 'email_collection_completed', 'email'])

        # Authenticate
        refresh = RefreshToken.for_user(user)
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(refresh.access_token)}')

        # Should be able to access usage stats (non-protected endpoint)
        response = api_client.get('/api/subscriptions/usage/')
        assert response.status_code == 200

        # Should be able to view posts (non-protected endpoint)
        response = api_client.get('/api/posts/')
        assert response.status_code == 200
