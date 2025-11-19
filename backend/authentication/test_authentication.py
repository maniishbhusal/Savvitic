"""
Comprehensive tests for authentication flow including:
- User profile endpoints
- Logout and token blacklisting
- JWT token validation
"""
import pytest
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

User = get_user_model()


@pytest.mark.django_db
class TestUserProfileView:
    """Test user profile retrieval and updates"""

    def test_get_profile_authenticated(self, authenticated_client, user):
        """Test that authenticated user can retrieve their profile"""
        response = authenticated_client.get('/api/auth/profile/')

        assert response.status_code == status.HTTP_200_OK
        assert response.data['username'] == user.username
        assert response.data['email'] == user.email
        assert 'reddit_id' in response.data

    def test_get_profile_unauthenticated(self, api_client):
        """Test that unauthenticated requests are rejected"""
        response = api_client.get('/api/auth/profile/')

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_update_profile(self, authenticated_client, user):
        """Test partial profile update via PATCH"""
        new_email = 'newemail@example.com'
        response = authenticated_client.patch(
            '/api/auth/profile/',
            {'email': new_email},
            format='json'
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.data['email'] == new_email

        # Verify database was updated
        user.refresh_from_db()
        assert user.email == new_email

    def test_update_profile_with_duplicate_email(self, authenticated_client, user):
        """Test that updating email to an existing email is rejected"""
        # Create another user with an email
        existing_user = User.objects.create_user(
            username='existing_user',
            reddit_id='existing_reddit_id',
            email='existing@example.com',
            email_verified=True
        )

        # Try to update current user's email to the existing user's email
        response = authenticated_client.patch(
            '/api/auth/profile/',
            {'email': existing_user.email},
            format='json'
        )

        # Should be rejected with validation error
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'email' in response.data
        assert 'already in use' in str(response.data['email']).lower()

        # Verify user's email was not changed
        user.refresh_from_db()
        assert user.email != existing_user.email

    def test_update_profile_with_own_email(self, authenticated_client, user):
        """Test that user can keep their own email (no change)"""
        # User updates profile with their current email (no change)
        response = authenticated_client.patch(
            '/api/auth/profile/',
            {'email': user.email},
            format='json'
        )

        # Should succeed (no conflict with self)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['email'] == user.email


@pytest.mark.django_db
class TestLogoutView:
    """Test logout functionality and token blacklisting"""

    def test_logout_successfully_blacklists_token(self, authenticated_client, user):
        """Test that logout properly blacklists the refresh token"""
        # Generate a refresh token for the user
        refresh = RefreshToken.for_user(user)
        refresh_token_str = str(refresh)

        # Verify token is initially valid (not blacklisted)
        initial_blacklisted_count = BlacklistedToken.objects.count()

        # Perform logout
        response = authenticated_client.post(
            '/api/auth/logout/',
            {'refresh_token': refresh_token_str},
            format='json'
        )

        assert response.status_code == status.HTTP_205_RESET_CONTENT
        assert response.data['message'] == 'Successfully logged out'

        # Verify token was blacklisted
        assert BlacklistedToken.objects.count() == initial_blacklisted_count + 1

        # Try to use the blacklisted token to refresh
        refresh_response = authenticated_client.post(
            '/api/token/refresh/',
            {'refresh': refresh_token_str},
            format='json'
        )

        # Should fail because token is blacklisted
        assert refresh_response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_logout_without_refresh_token(self, authenticated_client):
        """Test logout without providing refresh token still succeeds"""
        response = authenticated_client.post(
            '/api/auth/logout/',
            {},
            format='json'
        )

        assert response.status_code == status.HTTP_205_RESET_CONTENT
        assert response.data['message'] == 'Successfully logged out'

    def test_logout_unauthenticated(self, api_client):
        """Test that unauthenticated logout attempts are rejected"""
        response = api_client.post(
            '/api/auth/logout/',
            {'refresh_token': 'some_token'},
            format='json'
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_logout_with_invalid_token_format(self, authenticated_client):
        """Test logout with malformed refresh token"""
        response = authenticated_client.post(
            '/api/auth/logout/',
            {'refresh_token': 'invalid_token_format'},
            format='json'
        )

        # Should return error with structured error code
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'error' in response.data
        assert 'code' in response.data
        assert response.data['code'] == 'LOGOUT_FAILED'


@pytest.mark.django_db
class TestJWTTokenRefresh:
    """Test JWT token refresh functionality"""

    def test_refresh_token_successfully(self, api_client, user):
        """Test that refresh token generates new access token"""
        refresh = RefreshToken.for_user(user)
        refresh_token_str = str(refresh)
        old_access_token = str(refresh.access_token)

        response = api_client.post(
            '/api/token/refresh/',
            {'refresh': refresh_token_str},
            format='json'
        )

        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'expires_at' in response.data  # Custom field from CustomTokenRefreshView
        assert response.data['access'] != old_access_token

        # If rotation is enabled, should also return new refresh token
        if 'refresh' in response.data:
            assert response.data['refresh'] != refresh_token_str

    def test_refresh_with_invalid_token(self, api_client):
        """Test refresh with invalid token fails"""
        response = api_client.post(
            '/api/token/refresh/',
            {'refresh': 'invalid_refresh_token'},
            format='json'
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_refresh_with_blacklisted_token(self, api_client, user):
        """Test that blacklisted tokens cannot be refreshed"""
        refresh = RefreshToken.for_user(user)
        refresh_token_str = str(refresh)

        # Blacklist the token
        refresh.blacklist()

        # Try to use blacklisted token
        response = api_client.post(
            '/api/token/refresh/',
            {'refresh': refresh_token_str},
            format='json'
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestTokenRotation:
    """Test token rotation after refresh"""

    def test_token_rotation_blacklists_old_token(self, api_client, user):
        """Test that old refresh token is blacklisted after rotation"""
        refresh = RefreshToken.for_user(user)
        old_refresh_token = str(refresh)

        initial_blacklist_count = BlacklistedToken.objects.count()

        # Refresh the token
        response = api_client.post(
            '/api/token/refresh/',
            {'refresh': old_refresh_token},
            format='json'
        )

        assert response.status_code == status.HTTP_200_OK
        assert 'refresh' in response.data

        new_refresh_token = response.data['refresh']
        assert new_refresh_token != old_refresh_token

        # Old token should be blacklisted
        assert BlacklistedToken.objects.count() == initial_blacklist_count + 1

        # Try to use old token again - should fail
        response2 = api_client.post(
            '/api/token/refresh/',
            {'refresh': old_refresh_token},
            format='json'
        )

        assert response2.status_code == status.HTTP_401_UNAUTHORIZED

        # New token should work
        response3 = api_client.post(
            '/api/token/refresh/',
            {'refresh': new_refresh_token},
            format='json'
        )

        assert response3.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestAuthentication:
    """Test authentication with JWT tokens"""

    def test_access_protected_endpoint_with_valid_token(self, authenticated_client, user):
        """Test accessing protected endpoint with valid JWT token"""
        response = authenticated_client.get('/api/auth/profile/')

        assert response.status_code == status.HTTP_200_OK
        assert response.data['username'] == user.username

    def test_access_protected_endpoint_without_token(self, api_client):
        """Test that protected endpoints reject requests without tokens"""
        response = api_client.get('/api/auth/profile/')

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_access_protected_endpoint_with_invalid_token(self, api_client):
        """Test that protected endpoints reject invalid tokens"""
        api_client.credentials(HTTP_AUTHORIZATION='Bearer invalid_token_here')
        response = api_client.get('/api/auth/profile/')

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
