"""
Tests for email verification functionality
"""
import pytest
from django.core import mail
from django.utils import timezone
from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from datetime import timedelta
from unittest.mock import patch

User = get_user_model()


@pytest.fixture
def api_client():
    """API client for making requests"""
    return APIClient()


@pytest.fixture
def user(db):
    """Create a test user"""
    return User.objects.create_user(
        username='testuser',
        password='testpass123',
        reddit_id='reddit123'
    )


@pytest.fixture
def authenticated_client(api_client, user):
    """Authenticated API client"""
    api_client.force_authenticate(user=user)
    return api_client


@pytest.fixture
def user_with_unverified_email(user):
    """User with unverified email"""
    user.email = 'test@example.com'
    user.email_verified = False
    user.email_collection_completed = True
    user.save()
    return user


@pytest.fixture
def user_with_verified_email(user):
    """User with verified email"""
    user.email = 'verified@example.com'
    user.email_verified = True
    user.email_collection_completed = True
    user.save()
    return user


@pytest.mark.django_db
class TestEmailVerificationTokenGeneration:
    """Test token generation and validation"""

    def test_generate_verification_token(self, user):
        """Test generating a verification token"""
        token = user.generate_verification_token()

        assert token is not None
        assert len(token) > 20  # URL-safe tokens are long
        assert user.email_verification_token == token
        assert user.email_verification_sent_at is not None
        assert (timezone.now() - user.email_verification_sent_at).seconds < 5

    def test_token_is_unique(self, user):
        """Test that tokens are unique"""
        token1 = user.generate_verification_token()

        # Create another user and generate token
        user2 = User.objects.create_user(
            username='testuser2',
            password='testpass123',
            reddit_id='reddit456'
        )
        token2 = user2.generate_verification_token()

        assert token1 != token2

    def test_clear_verification_token(self, user):
        """Test clearing verification token"""
        user.generate_verification_token()
        assert user.email_verification_token is not None

        user.clear_verification_token()
        assert user.email_verification_token is None
        assert user.email_verification_sent_at is None

    def test_is_email_verification_expired_no_sent_at(self, user):
        """Test expiration check when no sent_at timestamp"""
        assert user.is_email_verification_expired is True

    def test_is_email_verification_expired_recent(self, user):
        """Test that recent tokens are not expired"""
        user.email_verification_sent_at = timezone.now()
        user.save()
        assert user.is_email_verification_expired is False

    def test_is_email_verification_expired_old(self, user):
        """Test that old tokens are expired"""
        user.email_verification_sent_at = timezone.now() - timedelta(hours=25)
        user.save()
        assert user.is_email_verification_expired is True


@pytest.mark.django_db
class TestSendVerificationEmailView:
    """Test sending verification emails"""

    def test_send_verification_email_success(self, authenticated_client, user):
        """Test successfully sending verification email"""
        from django.core.cache import cache
        cache.clear()  # Clear cache to avoid rate limiting from other tests

        user.email = 'test@example.com'
        user.email_collection_completed = True
        user.save()

        response = authenticated_client.post('/api/auth/send-verification-email/')

        assert response.status_code == status.HTTP_200_OK
        assert response.data['email'] == 'test@example.com'
        assert response.data['expires_in_hours'] == settings.EMAIL_VERIFICATION_EXPIRY_HOURS

        # Check token was generated
        user.refresh_from_db()
        assert user.email_verification_token is not None
        assert user.email_verification_sent_at is not None

    def test_send_verification_email_no_email(self, authenticated_client, user):
        """Test sending verification without email set"""
        response = authenticated_client.post('/api/auth/send-verification-email/')

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['code'] == 'NO_EMAIL'

    def test_send_verification_email_already_verified(self, authenticated_client, user_with_verified_email):
        """Test sending verification when already verified"""
        response = authenticated_client.post('/api/auth/send-verification-email/')

        assert response.status_code == status.HTTP_200_OK
        assert response.data['code'] == 'ALREADY_VERIFIED'

    def test_send_verification_email_rate_limiting(self, authenticated_client, user):
        """Test rate limiting for verification emails"""
        from django.core.cache import cache
        cache.clear()  # Clear cache before test

        user.email = 'test@example.com'
        user.email_collection_completed = True
        user.save()

        # Send 3 emails (max limit)
        for _ in range(3):
            response = authenticated_client.post('/api/auth/send-verification-email/')
            assert response.status_code == status.HTTP_200_OK

        # 4th attempt should be rate limited
        response = authenticated_client.post('/api/auth/send-verification-email/')
        assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS
        assert response.data['code'] == 'RATE_LIMIT_EXCEEDED'

    def test_send_verification_email_unauthenticated(self, api_client):
        """Test sending verification without authentication"""
        response = api_client.post('/api/auth/send-verification-email/')
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestVerifyEmailView:
    """Test email verification via token"""

    def test_verify_email_success(self, api_client, user_with_unverified_email):
        """Test successful email verification"""
        token = user_with_unverified_email.generate_verification_token()

        response = api_client.get(f'/api/auth/verify-email/{token}/')

        # Should redirect to success page
        assert response.status_code == status.HTTP_302_FOUND
        assert 'verify-email-success' in response.url

        # Check user is now verified and notifications auto-enabled
        user_with_unverified_email.refresh_from_db()
        assert user_with_unverified_email.email_verified is True
        assert user_with_unverified_email.email_verification_token is None
        assert user_with_unverified_email.email_notifications_enabled is True  # Auto-enabled

    def test_verify_email_invalid_token(self, api_client):
        """Test verification with invalid token"""
        response = api_client.get('/api/auth/verify-email/invalid-token-xyz/')

        assert response.status_code == status.HTTP_302_FOUND
        assert 'verify-email-error' in response.url
        assert 'reason=invalid' in response.url

    def test_verify_email_expired_token(self, api_client, user_with_unverified_email):
        """Test verification with expired token"""
        token = user_with_unverified_email.generate_verification_token()

        # Make token expired
        user_with_unverified_email.email_verification_sent_at = timezone.now() - timedelta(hours=25)
        user_with_unverified_email.save()

        response = api_client.get(f'/api/auth/verify-email/{token}/')

        assert response.status_code == status.HTTP_302_FOUND
        assert 'verify-email-error' in response.url

        # User should still be unverified
        user_with_unverified_email.refresh_from_db()
        assert user_with_unverified_email.email_verified is False

    def test_verify_email_already_verified(self, api_client, user_with_verified_email):
        """Test verification when already verified"""
        # Generate token and then verify user
        token = user_with_verified_email.generate_verification_token()
        user_with_verified_email.email_verified = True
        user_with_verified_email.save()

        # Try to verify again with same token - should fail (token for verified user)
        response = api_client.get(f'/api/auth/verify-email/{token}/')

        assert response.status_code == status.HTTP_302_FOUND
        assert 'verify-email-error' in response.url


@pytest.mark.django_db
class TestUserProfileEmailChange:
    """Test email change flow and automatic verification trigger"""

    def test_email_change_triggers_verification(self, authenticated_client, user):
        """Test that changing email triggers verification"""
        new_email = 'newemail@example.com'

        with patch('authentication.tasks.send_verification_email_task.delay') as mock_task:
            response = authenticated_client.patch(
                '/api/auth/profile/',
                {'email': new_email}
            )

            assert response.status_code == status.HTTP_200_OK

            # Check email was updated
            user.refresh_from_db()
            assert user.email == new_email
            assert user.email_verified is False
            assert user.email_notifications_enabled is False
            assert user.email_verification_token is not None

            # Check verification email was triggered
            mock_task.assert_called_once_with(user.id)

    def test_email_change_from_verified_to_new(self, authenticated_client, user_with_verified_email):
        """Test changing from verified email to new email"""
        old_email = user_with_verified_email.email
        new_email = 'different@example.com'

        with patch('authentication.tasks.send_verification_email_task.delay') as mock_task:
            response = authenticated_client.patch(
                '/api/auth/profile/',
                {'email': new_email}
            )

            assert response.status_code == status.HTTP_200_OK

            user_with_verified_email.refresh_from_db()
            assert user_with_verified_email.email == new_email
            assert user_with_verified_email.email_verified is False  # Re-verification required

            mock_task.assert_called_once()

    def test_no_verification_when_email_unchanged(self, authenticated_client, user_with_verified_email):
        """Test that unchanged email doesn't trigger verification"""
        original_email = user_with_verified_email.email

        with patch('authentication.tasks.send_verification_email_task.delay') as mock_task:
            response = authenticated_client.patch(
                '/api/auth/profile/',
                {'email': original_email}
            )

            assert response.status_code == status.HTTP_200_OK

            # Verification should not be triggered
            mock_task.assert_not_called()

            user_with_verified_email.refresh_from_db()
            assert user_with_verified_email.email_verified is True  # Still verified


@pytest.mark.django_db
class TestEmailSending:
    """Test actual email sending"""

    def test_verification_email_sent(self, authenticated_client, user, settings):
        """Test that verification email is actually sent"""
        # Override email backend for this test to use console backend
        settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'

        user.email = 'test@example.com'
        user.email_collection_completed = True
        user.save()

        # Clear mail outbox
        mail.outbox = []

        # Generate token first
        token = user.generate_verification_token()

        # Trigger email (synchronous for testing)
        from authentication.tasks import send_verification_email_task
        result = send_verification_email_task(user.id)

        assert result['success'] is True
        assert len(mail.outbox) == 1

        email = mail.outbox[0]
        assert email.to == ['test@example.com']
        assert 'Verify Your Email' in email.subject
        assert 'Savvitic' in email.body
        assert token in email.body

    def test_verification_email_contains_correct_link(self, user):
        """Test that verification email contains correct verification link"""
        user.email = 'test@example.com'
        user.email_collection_completed = True
        user.save()
        token = user.generate_verification_token()

        mail.outbox = []

        from authentication.tasks import send_verification_email_task
        send_verification_email_task(user.id)

        email = mail.outbox[0]
        expected_link = f"{settings.FRONTEND_URL}/verify-email/{token}"

        # Check both HTML and text versions
        assert expected_link in email.body or expected_link in email.alternatives[0][0]

    def test_verification_email_without_token(self, user):
        """Test email sending fails without token"""
        user.email = 'test@example.com'
        user.email_collection_completed = True
        user.email_verification_token = None
        user.save()

        from authentication.tasks import send_verification_email_task
        result = send_verification_email_task(user.id)

        assert result['success'] is False
        assert 'No verification token' in result['error']


@pytest.mark.django_db
class TestReminderEmailBlocking:
    """Test that reminders don't send emails to unverified addresses"""

    def test_reminder_email_blocked_for_unverified(self, user_with_unverified_email, settings):
        """Test that reminder emails are blocked for unverified users"""
        # Override email backend for this test
        settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'

        from reminders.models import Reminder
        from posts.models import SavedPost

        # Create a post and reminder
        post = SavedPost.objects.create(
            user=user_with_unverified_email,
            reddit_post_id='test123',
            title='Test Post',
            subreddit='test',
            post_type='text',
            url='https://reddit.com/test',
            reddit_created_at=timezone.now()
        )

        reminder = Reminder.objects.create(
            user=user_with_unverified_email,
            post=post,
            reminder_date=timezone.now(),
            message='Test reminder'
        )

        mail.outbox = []

        # Try to send reminder email
        from reminders.tasks import send_reminder_email
        send_reminder_email(reminder.id)

        # No email should be sent
        assert len(mail.outbox) == 0

    def test_reminder_email_sent_for_verified(self, user_with_verified_email, settings):
        """Test that reminder emails are sent for verified users"""
        # Override email backend for this test
        settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'

        from reminders.models import Reminder
        from posts.models import SavedPost

        user_with_verified_email.email_notifications_enabled = True
        user_with_verified_email.save()

        post = SavedPost.objects.create(
            user=user_with_verified_email,
            reddit_post_id='test456',
            title='Test Post 2',
            subreddit='test',
            post_type='text',
            url='https://reddit.com/test2',
            reddit_created_at=timezone.now()
        )

        reminder = Reminder.objects.create(
            user=user_with_verified_email,
            post=post,
            reminder_date=timezone.now(),
            message='Test reminder'
        )

        mail.outbox = []

        from reminders.tasks import send_reminder_email
        send_reminder_email(reminder.id)

        # Email should be sent
        assert len(mail.outbox) == 1
        assert mail.outbox[0].to == [user_with_verified_email.email]


@pytest.mark.django_db
class TestEmailVerificationSerialization:
    """Test that email verification fields are properly serialized"""

    def test_user_serializer_includes_verification_fields(self, authenticated_client, user_with_unverified_email):
        """Test that UserSerializer includes email verification fields"""
        response = authenticated_client.get('/api/auth/profile/')

        assert response.status_code == status.HTTP_200_OK
        assert 'email_verified' in response.data
        assert 'email_verification_sent_at' in response.data
        assert 'is_email_verification_expired' in response.data

    def test_verification_fields_are_read_only(self, authenticated_client, user):
        """Test that verification fields cannot be modified directly"""
        response = authenticated_client.patch(
            '/api/auth/profile/',
            {
                'email_verified': True,  # Try to set directly
                'email_verification_token': 'fake-token'
            }
        )

        user.refresh_from_db()
        assert user.email_verified is False  # Should not change
        assert user.email_verification_token is None  # Should not change
