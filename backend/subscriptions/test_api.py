"""Tests for subscriptions API endpoints."""

import pytest
from django.urls import reverse
from rest_framework import status


@pytest.mark.django_db
class TestUsageStatsAPI:
    """Test cases for usage statistics API endpoint."""

    def test_get_usage_stats_authenticated(self, api_client, user):
        """Test getting usage stats for authenticated user."""
        # Update auto-created subscription
        subscription = user.subscription
        subscription.posts_count = 50
        subscription.posts_limit = 100
        subscription.reminders_count = 0
        subscription.reminders_limit = 1
        subscription.save()

        # Authenticate
        api_client.force_authenticate(user=user)

        # Get usage stats
        url = reverse('subscriptions:usage-stats')
        response = api_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert data['tier'] == 'FREE'
        assert data['posts_used'] == 50
        assert data['posts_limit'] == 100
        assert data['reminders_used'] == 0
        assert data['reminders_limit'] == 1
        assert data['posts_percentage'] == 50.0
        assert data['is_premium'] is False
        assert data['can_import_more'] is True
        assert data['can_create_reminder'] is True

    def test_get_usage_stats_premium_user(self, api_client, user):
        """Test getting usage stats for PREMIUM user."""
        subscription = user.subscription
        subscription.tier = 'PREMIUM'
        subscription.posts_count = 500
        subscription.posts_limit = -1
        subscription.reminders_count = 10
        subscription.reminders_limit = -1
        subscription.save()

        api_client.force_authenticate(user=user)

        url = reverse('subscriptions:usage-stats')
        response = api_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert data['tier'] == 'PREMIUM'
        assert data['is_premium'] is True
        assert data['posts_percentage'] == 0
        assert data['can_import_more'] is True
        assert data['can_create_reminder'] is True

    def test_get_usage_stats_unauthenticated(self, api_client):
        """Test that unauthenticated requests are rejected."""
        url = reverse('subscriptions:usage-stats')
        response = api_client.get(url)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_get_usage_stats_at_limit(self, api_client, user):
        """Test usage stats when user is at limit."""
        subscription = user.subscription
        subscription.posts_count = 100
        subscription.posts_limit = 100
        subscription.reminders_count = 1
        subscription.reminders_limit = 1
        subscription.save()

        api_client.force_authenticate(user=user)

        url = reverse('subscriptions:usage-stats')
        response = api_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert data['posts_percentage'] == 100.0
        assert data['reminders_percentage'] == 100.0
        assert data['can_import_more'] is False
        assert data['can_create_reminder'] is False


@pytest.mark.django_db
class TestSubscriptionDetailAPI:
    """Test cases for subscription detail API endpoint."""

    def test_get_subscription_details(self, api_client, user):
        """Test getting subscription details."""
        subscription = user.subscription
        subscription.tier = 'FREE'
        subscription.posts_count = 25
        subscription.posts_limit = 100
        subscription.save()

        api_client.force_authenticate(user=user)

        url = reverse('subscriptions:subscription-detail')
        response = api_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert data['tier'] == 'FREE'
        assert data['posts_limit'] == 100
        assert data['posts_count'] == 25
        assert data['subscription_status'] == 'ACTIVE'
        assert 'usage_stats' in data

    def test_get_subscription_details_unauthenticated(self, api_client):
        """Test that unauthenticated requests are rejected."""
        url = reverse('subscriptions:subscription-detail')
        response = api_client.get(url)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestLimitEnforcement:
    """Test cases for usage limit enforcement."""

    def test_free_user_at_posts_limit(self, api_client, user):
        """Test that FREE user at limit cannot import."""
        subscription = user.subscription
        subscription.posts_count = 100
        subscription.posts_limit = 100
        subscription.save()

        api_client.force_authenticate(user=user)

        url = reverse('subscriptions:usage-stats')
        response = api_client.get(url)

        data = response.json()
        assert data['can_import_more'] is False

    def test_free_user_at_reminders_limit(self, api_client, user):
        """Test that FREE user at reminder limit cannot create more."""
        subscription = user.subscription
        subscription.reminders_count = 1
        subscription.reminders_limit = 1
        subscription.save()

        api_client.force_authenticate(user=user)

        url = reverse('subscriptions:usage-stats')
        response = api_client.get(url)

        data = response.json()
        assert data['can_create_reminder'] is False

    def test_premium_user_unlimited_access(self, api_client, user):
        """Test that PREMIUM user has unlimited access."""
        subscription = user.subscription
        subscription.tier = 'PREMIUM'
        subscription.posts_count = 10000
        subscription.posts_limit = -1
        subscription.reminders_count = 100
        subscription.reminders_limit = -1
        subscription.save()

        api_client.force_authenticate(user=user)

        url = reverse('subscriptions:usage-stats')
        response = api_client.get(url)

        data = response.json()
        assert data['can_import_more'] is True
        assert data['can_create_reminder'] is True


@pytest.mark.django_db
class TestDodoPaymentsEndpoints:
    """Test cases for DodoPayments integration endpoints (Phase 6 - implemented)."""

    def test_create_checkout_requires_config(self, api_client, user):
        """Test that create-checkout endpoint properly handles missing config."""
        from unittest.mock import patch

        api_client.force_authenticate(user=user)

        url = reverse('subscriptions:create-checkout')

        # Mock configuration error
        with patch('subscriptions.dodo_client.get_dodo_client') as mock_client:
            mock_client.side_effect = ValueError("DODO_API_KEY is not configured")
            response = api_client.post(url)

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert response.json()['code'] == 'CONFIGURATION_ERROR'

    def test_cancel_subscription_requires_premium(self, api_client, user):
        """Test that cancel endpoint requires Premium tier."""
        api_client.force_authenticate(user=user)

        url = reverse('subscriptions:cancel')
        response = api_client.post(url)

        # FREE user cannot cancel (no Premium subscription)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()['code'] == 'NOT_PREMIUM'

    def test_billing_portal_requires_customer_id(self, api_client, user):
        """Test that billing-portal endpoint requires customer ID."""
        api_client.force_authenticate(user=user)

        url = reverse('subscriptions:billing-portal')
        response = api_client.get(url)

        # User has no dodo_customer_id yet
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()['code'] == 'NO_CUSTOMER_ID'

    def test_webhook_endpoint_no_auth_required(self, api_client):
        """Test that webhook endpoint doesn't require authentication."""
        from unittest.mock import patch

        url = reverse('subscriptions:webhook')

        # Mock signature verification to fail
        with patch('subscriptions.utils.verify_dodo_webhook', return_value=False):
            response = api_client.post(url, data={'type': 'test'}, format='json')

        # Should return 400 (bad request) not 401 (unauthorized)
        # This confirms no auth is required (verified by signature instead)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
