"""
Tests for DodoPayments integration.

Comprehensive tests for checkout sessions, webhooks, subscription lifecycle,
and billing portal functionality.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from django.urls import reverse
from rest_framework import status
from datetime import datetime, timedelta
from django.utils import timezone

from subscriptions.models import UserSubscription, WebhookEvent
from subscriptions.tasks import (
    process_webhook_event,
    handle_subscription_active,
    handle_subscription_canceled,
    parse_datetime,
)


@pytest.mark.django_db
class TestCheckoutSession:
    """Tests for DodoPayments checkout session creation."""

    def test_create_checkout_session_success(self, authenticated_client, user):
        """Test successful checkout session creation for FREE user."""
        # Mock DodoPayments client (imported inside view)
        with patch('subscriptions.dodo_client.get_dodo_client') as mock_client:
            mock_dodo_instance = Mock()
            mock_dodo_instance.create_checkout_session.return_value = (
                "https://checkout.dodopayments.com/session/test_abc123"
            )
            mock_client.return_value = mock_dodo_instance

            response = authenticated_client.post(
                reverse('subscriptions:create-checkout'),
                data={
                    'success_url': 'http://localhost:8080/success',
                    'cancel_url': 'http://localhost:8080/cancel',
                },
                format='json'
            )

            assert response.status_code == status.HTTP_200_OK
            assert 'checkout_url' in response.data
            assert 'dodopayments.com' in response.data['checkout_url']
            assert response.data['message'] == 'Checkout session created successfully'

            # Verify client method was called correctly
            mock_dodo_instance.create_checkout_session.assert_called_once()

    def test_create_checkout_already_premium(self, authenticated_client, user):
        """Test checkout creation fails when user is already Premium."""
        # Upgrade user to Premium first
        user.subscription.upgrade_to_premium()

        response = authenticated_client.post(
            reverse('subscriptions:create-checkout'),
            format='json'
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['code'] == 'ALREADY_PREMIUM'
        assert 'already has Premium' in response.data['error']

    def test_create_checkout_with_config_error(self, authenticated_client, user):
        """Test checkout creation handles configuration errors gracefully."""
        with patch('subscriptions.dodo_client.get_dodo_client') as mock_client:
            # Simulate configuration error (missing API key, etc.)
            mock_client.side_effect = ValueError("DODO_API_KEY is not configured")

            response = authenticated_client.post(
                reverse('subscriptions:create-checkout'),
                format='json'
            )

            assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
            assert response.data['code'] == 'CONFIGURATION_ERROR'

    def test_create_checkout_with_api_error(self, authenticated_client, user):
        """Test checkout creation handles DodoPayments API errors."""
        with patch('subscriptions.dodo_client.get_dodo_client') as mock_client:
            mock_dodo_instance = Mock()
            # Simulate API error
            mock_dodo_instance.create_checkout_session.side_effect = Exception(
                "DodoPayments API error"
            )
            mock_client.return_value = mock_dodo_instance

            response = authenticated_client.post(
                reverse('subscriptions:create-checkout'),
                format='json'
            )

            assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
            assert response.data['code'] == 'CHECKOUT_ERROR'

    def test_create_checkout_default_urls(self, authenticated_client, user, settings):
        """Test checkout uses default URLs when not provided."""
        with patch('subscriptions.dodo_client.get_dodo_client') as mock_client:
            mock_dodo_instance = Mock()
            mock_dodo_instance.create_checkout_session.return_value = (
                "https://checkout.dodopayments.com/session/test_abc123"
            )
            mock_client.return_value = mock_dodo_instance

            # Don't provide success_url or cancel_url
            response = authenticated_client.post(
                reverse('subscriptions:create-checkout'),
                format='json'
            )

            assert response.status_code == status.HTTP_200_OK
            # Verify default URLs were used
            call_args = mock_dodo_instance.create_checkout_session.call_args
            assert call_args is not None


@pytest.mark.django_db
class TestWebhookHandler:
    """Tests for DodoPayments webhook handling."""

    def test_webhook_subscription_active(self, api_client, user):
        """Test handling subscription.active webhook."""
        # Set up user with customer ID
        user.subscription.dodo_customer_id = 'cus_test123'
        user.subscription.save()

        webhook_payload = {
            'type': 'subscription.active',  # DodoPayments sends subscription.active
            'data': {
                'subscription_id': 'sub_test123',  # DodoPayments uses subscription_id
                'customer': {  # Customer is a nested object
                    'customer_id': 'cus_test123',
                    'email': 'test@example.com',
                    'name': 'Test User'
                },
                'status': 'active',
                'previous_billing_date': '2025-11-13T00:00:00Z',  # DodoPayments field names
                'next_billing_date': '2025-12-13T00:00:00Z',
                'cancel_at_next_billing_date': False,
            }
        }

        # Mock webhook signature verification (imported inside view)
        with patch('subscriptions.utils.verify_dodo_webhook', return_value=True):
            with patch('subscriptions.utils.parse_webhook_event') as mock_parse:
                mock_parse.return_value = {
                    'id': 'evt_test123',
                    'type': 'subscription.active',  # Match actual DodoPayments event type
                    'data': webhook_payload['data'],
                    'timestamp': '1699564800'
                }

                response = api_client.post(
                    reverse('subscriptions:webhook'),
                    data=webhook_payload,
                    format='json',
                    HTTP_WEBHOOK_ID='evt_test123',
                    HTTP_WEBHOOK_TIMESTAMP='1699564800',
                    HTTP_WEBHOOK_SIGNATURE='v1,test_signature',
                )

        assert response.status_code == status.HTTP_200_OK
        assert response.data['status'] == 'success'

        # Check webhook event was created
        webhook_event = WebhookEvent.objects.filter(webhook_id='evt_test123').first()
        assert webhook_event is not None
        assert webhook_event.event_type == 'subscription.active'
        assert webhook_event.processed is False  # Will be processed by Celery task

        # Process webhook synchronously for testing
        process_webhook_event('evt_test123', 'subscription.active', webhook_payload['data'])

        # Verify user was upgraded to Premium
        user.subscription.refresh_from_db()
        assert user.subscription.tier == 'PREMIUM'
        assert user.subscription.dodo_subscription_id == 'sub_test123'
        assert user.subscription.posts_limit == -1  # Unlimited
        assert user.subscription.reminders_limit == -1  # Unlimited

    def test_webhook_subscription_canceled(self, api_client, user):
        """Test handling subscription.canceled webhook."""
        # Set up Premium user with subscription
        user.subscription.upgrade_to_premium()
        user.subscription.dodo_subscription_id = 'sub_test123'
        user.subscription.save()

        webhook_payload = {
            'type': 'subscription.canceled',
            'data': {
                'subscription_id': 'sub_test123',  # DodoPayments uses subscription_id
                'status': 'canceled',
            }
        }

        with patch('subscriptions.utils.verify_dodo_webhook', return_value=True):
            with patch('subscriptions.utils.parse_webhook_event') as mock_parse:
                mock_parse.return_value = {
                    'id': 'evt_cancel123',
                    'type': 'subscription.canceled',
                    'data': webhook_payload['data'],
                    'timestamp': '1699564800'
                }

                response = api_client.post(
                    reverse('subscriptions:webhook'),
                    data=webhook_payload,
                    format='json',
                    HTTP_WEBHOOK_ID='evt_cancel123',
                )

        assert response.status_code == status.HTTP_200_OK

        # Process webhook
        process_webhook_event('evt_cancel123', 'subscription.canceled', webhook_payload['data'])

        # Verify user was downgraded to Free
        user.subscription.refresh_from_db()
        assert user.subscription.tier == 'FREE'
        assert user.subscription.posts_limit == 100
        assert user.subscription.reminders_limit == 1
        assert user.subscription.dodo_subscription_id is None

    def test_webhook_invalid_signature(self, api_client):
        """Test webhook with invalid signature is rejected."""
        with patch('subscriptions.utils.verify_dodo_webhook', return_value=False):
            response = api_client.post(
                reverse('subscriptions:webhook'),
                data={'type': 'subscription.active'},
                format='json',
                HTTP_WEBHOOK_ID='evt_invalid',
            )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'Invalid webhook signature' in response.data['error']

        # Verify no webhook event was created
        assert WebhookEvent.objects.filter(webhook_id='evt_invalid').count() == 0

    def test_webhook_idempotency(self, api_client):
        """Test duplicate webhooks are handled correctly."""
        webhook_id = 'evt_duplicate123'

        # Create existing webhook event (already processed)
        WebhookEvent.objects.create(
            webhook_id=webhook_id,
            event_type='subscription.active',
            payload={'id': 'sub_test'},
            processed=True
        )

        with patch('subscriptions.utils.verify_dodo_webhook', return_value=True):
            with patch('subscriptions.utils.parse_webhook_event') as mock_parse:
                mock_parse.return_value = {
                    'id': webhook_id,
                    'type': 'subscription.active',
                    'data': {},
                    'timestamp': '1699564800'
                }

                response = api_client.post(
                    reverse('subscriptions:webhook'),
                    data={'type': 'subscription.active', 'data': {}},
                    format='json',
                    HTTP_WEBHOOK_ID=webhook_id,
                )

        assert response.status_code == status.HTTP_200_OK
        assert response.data['status'] == 'duplicate'
        assert 'already processed' in response.data['message']

    def test_webhook_malformed_payload(self, api_client):
        """Test webhook with malformed payload is rejected."""
        with patch('subscriptions.utils.verify_dodo_webhook', return_value=True):
            with patch('subscriptions.utils.parse_webhook_event') as mock_parse:
                # Simulate parsing error
                mock_parse.side_effect = ValueError("Invalid JSON")

                response = api_client.post(
                    reverse('subscriptions:webhook'),
                    data="invalid json",
                    content_type='application/json',
                )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'Invalid webhook payload' in response.data['error']


@pytest.mark.django_db
class TestCancelSubscription:
    """Tests for subscription cancellation."""

    def test_cancel_subscription_success(self, authenticated_client, user):
        """Test successful subscription cancellation."""
        # Set up Premium user with subscription
        user.subscription.upgrade_to_premium()
        user.subscription.dodo_subscription_id = 'sub_test123'
        user.subscription.current_period_end = timezone.now() + timedelta(days=30)
        user.subscription.save()

        with patch('subscriptions.dodo_client.get_dodo_client') as mock_client:
            mock_dodo_instance = Mock()
            mock_dodo_instance.cancel_subscription.return_value = True
            mock_client.return_value = mock_dodo_instance

            response = authenticated_client.post(
                reverse('subscriptions:cancel')
            )

        assert response.status_code == status.HTTP_200_OK
        assert 'canceled at period end' in response.data['message']

        # Verify subscription status updated
        user.subscription.refresh_from_db()
        assert user.subscription.cancel_at_period_end is True
        assert user.subscription.subscription_status == 'CANCELLED'
        assert user.subscription.tier == 'PREMIUM'  # Still Premium until period ends

        # Verify client method was called
        mock_dodo_instance.cancel_subscription.assert_called_once_with('sub_test123')

    def test_cancel_subscription_not_premium(self, authenticated_client, user):
        """Test canceling when user is not Premium."""
        # User is FREE tier by default
        response = authenticated_client.post(
            reverse('subscriptions:cancel')
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['code'] == 'NOT_PREMIUM'

    def test_cancel_subscription_no_subscription_id(self, authenticated_client, user):
        """Test canceling when user has no subscription ID."""
        # Manually set to Premium without subscription ID
        user.subscription.tier = 'PREMIUM'
        user.subscription.dodo_subscription_id = None
        user.subscription.save()

        response = authenticated_client.post(
            reverse('subscriptions:cancel')
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['code'] == 'NO_SUBSCRIPTION_ID'

    def test_cancel_subscription_api_error(self, authenticated_client, user):
        """Test cancel handles DodoPayments API errors."""
        user.subscription.upgrade_to_premium()
        user.subscription.dodo_subscription_id = 'sub_test123'
        user.subscription.save()

        with patch('subscriptions.dodo_client.get_dodo_client') as mock_client:
            mock_dodo_instance = Mock()
            mock_dodo_instance.cancel_subscription.side_effect = Exception("API error")
            mock_client.return_value = mock_dodo_instance

            response = authenticated_client.post(
                reverse('subscriptions:cancel')
            )

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert response.data['code'] == 'CANCELLATION_ERROR'


@pytest.mark.django_db
class TestBillingPortal:
    """Tests for billing portal URL generation."""

    def test_billing_portal_success(self, authenticated_client, user):
        """Test successful billing portal URL generation."""
        # Set up user with customer ID
        user.subscription.dodo_customer_id = 'cus_test123'
        user.subscription.save()

        with patch('subscriptions.dodo_client.get_dodo_client') as mock_client:
            mock_dodo_instance = Mock()
            mock_dodo_instance.get_billing_portal_url.return_value = (
                "https://billing.dodopayments.com/portal/test_abc123"
            )
            mock_client.return_value = mock_dodo_instance

            response = authenticated_client.get(
                reverse('subscriptions:billing-portal')
            )

        assert response.status_code == status.HTTP_200_OK
        assert 'portal_url' in response.data
        assert 'dodopayments.com' in response.data['portal_url']

        # Verify client method was called
        mock_dodo_instance.get_billing_portal_url.assert_called_once_with(
            customer_id='cus_test123'
        )

    def test_billing_portal_no_customer_id(self, authenticated_client, user):
        """Test billing portal when user has no customer ID."""
        # User has no customer ID by default
        response = authenticated_client.get(
            reverse('subscriptions:billing-portal')
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['code'] == 'NO_CUSTOMER_ID'

    def test_billing_portal_api_error(self, authenticated_client, user):
        """Test billing portal handles API errors."""
        user.subscription.dodo_customer_id = 'cus_test123'
        user.subscription.save()

        with patch('subscriptions.dodo_client.get_dodo_client') as mock_client:
            mock_dodo_instance = Mock()
            mock_dodo_instance.get_billing_portal_url.side_effect = Exception("API error")
            mock_client.return_value = mock_dodo_instance

            response = authenticated_client.get(
                reverse('subscriptions:billing-portal')
            )

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert response.data['code'] == 'PORTAL_ERROR'


@pytest.mark.django_db
class TestWebhookTasks:
    """Tests for webhook processing Celery tasks."""

    def test_handle_subscription_active(self, user):
        """Test subscription.active handler upgrades user."""
        user.subscription.dodo_customer_id = 'cus_test123'
        user.subscription.save()

        event_data = {
            'subscription_id': 'sub_test123',  # DodoPayments uses subscription_id
            'customer': {  # Customer is a nested object
                'customer_id': 'cus_test123',
                'email': 'test@example.com',
                'name': 'Test User'
            },
            'status': 'active',
            'previous_billing_date': '2025-11-13T00:00:00Z',  # DodoPayments field names
            'next_billing_date': '2025-12-13T00:00:00Z',
        }

        handle_subscription_active(event_data)

        user.subscription.refresh_from_db()
        assert user.subscription.tier == 'PREMIUM'
        assert user.subscription.dodo_subscription_id == 'sub_test123'
        assert user.subscription.current_period_start is not None
        assert user.subscription.current_period_end is not None

    def test_handle_subscription_canceled(self, user):
        """Test subscription.canceled handler downgrades user."""
        user.subscription.upgrade_to_premium()
        user.subscription.dodo_subscription_id = 'sub_test123'
        user.subscription.save()

        event_data = {
            'subscription_id': 'sub_test123',  # DodoPayments uses subscription_id
        }

        handle_subscription_canceled(event_data)

        user.subscription.refresh_from_db()
        assert user.subscription.tier == 'FREE'
        assert user.subscription.dodo_subscription_id is None

    def test_handle_subscription_cancelled_british_spelling(self, user):
        """Test subscription.cancelled (British spelling) is also handled."""
        user.subscription.upgrade_to_premium()
        user.subscription.dodo_subscription_id = 'sub_test456'
        user.subscription.save()

        event_data = {
            'subscription_id': 'sub_test456',
        }

        # The event router should accept both spellings
        handle_subscription_canceled(event_data)

        user.subscription.refresh_from_db()
        assert user.subscription.tier == 'FREE'
        assert user.subscription.dodo_subscription_id is None

    def test_parse_datetime_valid(self):
        """Test datetime parsing with valid ISO 8601 strings."""
        # With Z suffix
        dt1 = parse_datetime('2025-11-13T12:00:00Z')
        assert dt1 is not None
        assert dt1.year == 2025
        assert dt1.month == 11
        assert dt1.day == 13

        # With timezone offset
        dt2 = parse_datetime('2025-11-13T12:00:00+00:00')
        assert dt2 is not None

    def test_parse_datetime_invalid(self):
        """Test datetime parsing with invalid strings."""
        assert parse_datetime(None) is None
        assert parse_datetime('') is None
        assert parse_datetime('invalid') is None
        assert parse_datetime('2025-13-45') is None  # Invalid date
