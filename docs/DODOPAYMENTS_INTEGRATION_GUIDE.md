# DodoPayments Integration Guide

**A comprehensive guide to integrating DodoPayments (Stripe alternative) into your Django + React SaaS application.**

---

## Table of Contents

1. [Overview](#overview)
2. [Why DodoPayments?](#why-dodopayments)
3. [Architecture Overview](#architecture-overview)
4. [Setup & Configuration](#setup--configuration)
5. [Backend Implementation](#backend-implementation)
6. [Frontend Implementation](#frontend-implementation)
7. [Webhook Integration](#webhook-integration)
8. [Common Issues & Solutions](#common-issues--solutions)
9. [Testing](#testing)
10. [Production Checklist](#production-checklist)
11. [Code Examples](#code-examples)

---

## Overview

DodoPayments is a modern payment gateway similar to Stripe, designed for subscription billing. This guide documents the complete integration process for a Django backend + React frontend SaaS application.

**What we built:**
- Subscription checkout flow (Free → Premium upgrade)
- Webhook event handling (subscription lifecycle)
- Billing portal integration
- Subscription management (upgrade, cancel, renew)

**Tech Stack:**
- Backend: Django 5.2.7 + Django REST Framework
- Frontend: React 18 + TypeScript + Vite
- Payment Gateway: DodoPayments Python SDK
- Webhooks: Standard Webhooks specification (HMAC SHA256)

---

## Why DodoPayments?

### Advantages
- ✅ Simple API (easier than Stripe)
- ✅ Official Python SDK
- ✅ Modern webhook standard (HMAC SHA256)
- ✅ Built-in customer portal
- ✅ Test mode for development
- ✅ Good documentation

### Limitations
- ❌ Smaller ecosystem than Stripe
- ❌ Fewer payment methods
- ❌ Less mature (newer platform)

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                         Frontend (React)                     │
│  - Settings page with upgrade button                         │
│  - Checkout success page                                     │
│  - Subscription display & management                         │
└───────────────────┬─────────────────────────────────────────┘
                    │
                    ↓ HTTP Requests (axios)
┌─────────────────────────────────────────────────────────────┐
│                    Backend (Django REST API)                 │
│  - /subscriptions/create-checkout/  (creates session)        │
│  - /subscriptions/cancel/           (cancels subscription)   │
│  - /subscriptions/billing-portal/   (portal URL)             │
│  - /subscriptions/webhook/          (handles events)         │
└───────────────────┬─────────────────────────────────────────┘
                    │
                    ↓ DodoPayments Python SDK
┌─────────────────────────────────────────────────────────────┐
│                    DodoPayments API                          │
│  - Checkout session creation                                 │
│  - Customer management                                       │
│  - Subscription management                                   │
│  - Webhook event delivery                                    │
└─────────────────────────────────────────────────────────────┘
```

### Data Flow

**1. Checkout Flow:**
```
User clicks "Upgrade"
  → Frontend calls /create-checkout/
  → Backend creates DodoPayments customer (if needed)
  → Backend creates checkout session
  → Backend returns checkout_url
  → Frontend redirects to DodoPayments hosted page
  → User completes payment
  → DodoPayments redirects to success_url
  → DodoPayments sends webhook (subscription.active)
  → Backend processes webhook, upgrades user to Premium
```

**2. Webhook Flow:**
```
DodoPayments event occurs (payment success, subscription cancel, etc.)
  → DodoPayments sends POST request to /webhook/
  → Backend verifies HMAC signature
  → Backend saves webhook to database (idempotency)
  → Backend queues Celery task
  → Celery task processes event asynchronously
  → Database updated (user subscription tier, status, etc.)
```

---

## Setup & Configuration

### 1. Install DodoPayments SDK

```bash
pip install dodopayments
```

Add to `requirements.txt`:
```
dodopayments==1.0.0  # Use latest version
```

### 2. Environment Variables

Create `.env` file in backend:

```bash
# DodoPayments Configuration
DODO_API_KEY=your_test_api_key_here
DODO_WEBHOOK_SECRET=whsec_your_webhook_secret_here
DODO_ENVIRONMENT=test_mode  # or live_mode for production
DODO_PREMIUM_PLAN_ID=prod_abc123xyz  # Your premium plan/product ID

# Frontend URL (for redirects)
FRONTEND_URL=http://localhost:8080
```

**Where to find these values:**
1. Login to DodoPayments Dashboard
2. **API Key**: Settings → API Keys → Create/Copy test key
3. **Webhook Secret**: Webhooks → Add endpoint → Copy signing secret
4. **Plan ID**: Products → Create product → Copy product ID
5. **Environment**: Use `test_mode` for dev, `live_mode` for production

### 3. Django Settings

**`backend/config/settings/base.py`:**
```python
# DodoPayments
DODO_API_KEY = os.getenv('DODO_API_KEY')
DODO_WEBHOOK_SECRET = os.getenv('DODO_WEBHOOK_SECRET')
DODO_ENVIRONMENT = os.getenv('DODO_ENVIRONMENT', 'test_mode')
DODO_PREMIUM_PLAN_ID = os.getenv('DODO_PREMIUM_PLAN_ID')
FRONTEND_URL = os.getenv('FRONTEND_URL', 'http://localhost:8080')
```

**`backend/config/settings/development.py`:**
```python
# DodoPayments webhook verification bypass for local development with ngrok
# SECURITY: This should NEVER be True in production!
# Ngrok modifies requests which breaks webhook signature verification.
# For production, always use proper signature verification.
BYPASS_WEBHOOK_VERIFICATION = True  # Only for local dev with ngrok
```

**`backend/config/settings/production.py`:**
```python
# NEVER bypass webhook verification in production!
BYPASS_WEBHOOK_VERIFICATION = False

# Ensure environment variables are set
assert os.getenv('DODO_API_KEY'), "DODO_API_KEY must be set in production"
assert os.getenv('DODO_WEBHOOK_SECRET'), "DODO_WEBHOOK_SECRET must be set in production"
assert os.getenv('DODO_PREMIUM_PLAN_ID'), "DODO_PREMIUM_PLAN_ID must be set in production"
```

### 4. DodoPayments Dashboard Setup

**Create a Product:**
1. Go to Products → New Product
2. Name: "Premium Subscription"
3. Price: $9.99/month (or your price)
4. Recurring: Yes, Monthly
5. Copy the Product ID → Save to `DODO_PREMIUM_PLAN_ID`

**Setup Webhook Endpoint:**
1. Go to Webhooks → Add Endpoint
2. URL: `https://yourdomain.com/api/subscriptions/webhook/`
3. For local dev with ngrok: `https://abc123.ngrok-free.app/api/subscriptions/webhook/`
4. Events to listen:
   - `subscription.active`
   - `subscription.cancelled` (British spelling!)
   - `subscription.renewed`
   - `subscription.expired`
   - `payment.succeeded`
   - `payment.failed`
5. Copy Signing Secret → Save to `DODO_WEBHOOK_SECRET`

---

## Backend Implementation

### File Structure

```
backend/
├── subscriptions/
│   ├── models.py              # UserSubscription, WebhookEvent
│   ├── dodo_client.py         # DodoPayments API wrapper
│   ├── utils.py               # Webhook signature verification
│   ├── tasks.py               # Celery webhook processing
│   ├── views.py               # API endpoints
│   ├── serializers.py         # DRF serializers
│   ├── admin.py               # Django admin config
│   └── urls.py                # URL routing
```

### 1. Models

**`backend/subscriptions/models.py`:**

```python
from django.db import models
from django.conf import settings

class UserSubscription(models.Model):
    """User subscription model for FREE/PREMIUM tiers."""

    TIER_CHOICES = [
        ('FREE', 'Free'),
        ('PREMIUM', 'Premium'),
    ]

    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('CANCELLED', 'Cancelled'),
        ('EXPIRED', 'Expired'),
        ('PAST_DUE', 'Past Due'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='subscription'
    )

    # Subscription tier
    tier = models.CharField(max_length=10, choices=TIER_CHOICES, default='FREE')

    # Usage tracking
    posts_count = models.IntegerField(default=0)
    posts_limit = models.IntegerField(default=100)  # -1 = unlimited
    reminders_count = models.IntegerField(default=0)
    reminders_limit = models.IntegerField(default=1)  # -1 = unlimited

    # DodoPayments integration
    dodo_customer_id = models.CharField(max_length=255, null=True, blank=True)
    dodo_subscription_id = models.CharField(max_length=255, null=True, blank=True)
    subscription_status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='ACTIVE'
    )
    current_period_start = models.DateTimeField(null=True, blank=True)
    current_period_end = models.DateTimeField(null=True, blank=True)
    cancel_at_period_end = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def upgrade_to_premium(self):
        """Upgrade user to Premium tier with unlimited limits."""
        self.tier = 'PREMIUM'
        self.posts_limit = -1  # Unlimited
        self.reminders_limit = -1  # Unlimited
        self.subscription_status = 'ACTIVE'
        self.save(update_fields=[
            'tier', 'posts_limit', 'reminders_limit',
            'subscription_status', 'updated_at'
        ])

    def downgrade_to_free(self):
        """Downgrade user to Free tier with limits."""
        self.tier = 'FREE'
        self.posts_limit = 100
        self.reminders_limit = 1
        self.subscription_status = 'CANCELLED'
        self.dodo_subscription_id = None
        self.cancel_at_period_end = False
        self.save(update_fields=[
            'tier', 'posts_limit', 'reminders_limit',
            'subscription_status', 'dodo_subscription_id',
            'cancel_at_period_end', 'updated_at'
        ])


class WebhookEvent(models.Model):
    """Track DodoPayments webhook events for idempotency."""

    webhook_id = models.CharField(max_length=255, unique=True, db_index=True)
    event_type = models.CharField(max_length=100)
    payload = models.JSONField()
    processed = models.BooleanField(default=False)
    processed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'webhook_events'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['webhook_id']),
            models.Index(fields=['event_type']),
            models.Index(fields=['processed', 'created_at']),
        ]

    def __str__(self):
        status = "processed" if self.processed else "pending"
        return f"{self.event_type} - {self.webhook_id} ({status})"
```

**Why WebhookEvent model?**
- **Idempotency**: Prevents processing the same webhook twice
- **Debugging**: Keep audit trail of all webhook events
- **Retry Safety**: If Celery task fails, we know which events are unprocessed

### 2. DodoPayments Client

**`backend/subscriptions/dodo_client.py`:**

```python
import logging
from typing import Dict, Any, Optional
from django.conf import settings
from dodopayments import DodoPayments

logger = logging.getLogger(__name__)


class DodoPaymentsClient:
    """Wrapper for DodoPayments Python SDK."""

    def __init__(self):
        if not settings.DODO_API_KEY:
            raise ValueError("DODO_API_KEY is not configured")

        self.client = DodoPayments(
            bearer_token=settings.DODO_API_KEY,
            environment=settings.DODO_ENVIRONMENT,
        )
        logger.info(f"Initialized DodoPayments in {settings.DODO_ENVIRONMENT} mode")

    def create_customer(self, user) -> Dict[str, Any]:
        """Create a customer in DodoPayments."""
        try:
            # Use notification_email if available, otherwise placeholder
            email = user.notification_email or f"{user.username}@placeholder.com"

            customer = self.client.customers.create(
                email=email,
                name=user.username,
            )

            logger.info(
                f"Created DodoPayments customer for user {user.id}",
                extra={'user_id': user.id, 'customer_id': customer.customer_id}
            )

            return {
                'id': customer.customer_id,
                'email': email,
                'name': user.username,
            }
        except Exception as e:
            logger.error(
                f"Failed to create customer: {str(e)}",
                exc_info=True,
                extra={'user_id': user.id}
            )
            raise

    def create_checkout_session(
        self,
        user,
        product_id: Optional[str] = None,
        success_url: Optional[str] = None,
        cancel_url: Optional[str] = None
    ) -> str:
        """Create a checkout session for subscription payment."""
        try:
            product_id = product_id or settings.DODO_PREMIUM_PLAN_ID
            if not product_id:
                raise ValueError("DODO_PREMIUM_PLAN_ID not configured")

            # IMPORTANT: Create customer BEFORE checkout
            # This links payment to your user
            subscription = user.subscription

            if not subscription.dodo_customer_id:
                customer_data = self.create_customer(user)
                subscription.dodo_customer_id = customer_data['id']
                subscription.save(update_fields=['dodo_customer_id'])

            customer_id = subscription.dodo_customer_id

            # Default URLs
            if not success_url:
                success_url = f"{settings.FRONTEND_URL}/checkout/success"

            # Create checkout session
            session = self.client.checkout_sessions.create(
                product_cart=[
                    {
                        "product_id": product_id,
                        "quantity": 1,
                    }
                ],
                customer={"customer_id": customer_id},
                return_url=success_url,  # DodoPayments uses single return_url
            )

            logger.info(
                f"Created checkout session for user {user.id}",
                extra={
                    'user_id': user.id,
                    'session_id': session.session_id,
                    'product_id': product_id
                }
            )

            return session.checkout_url

        except Exception as e:
            logger.error(
                f"Failed to create checkout: {str(e)}",
                exc_info=True,
                extra={'user_id': user.id}
            )
            raise

    def cancel_subscription(self, subscription_id: str) -> bool:
        """Cancel subscription at end of billing period."""
        try:
            # DodoPayments uses 'cancel_at_next_billing_date' NOT 'cancel_at_period_end'
            self.client.subscriptions.update(
                subscription_id,
                cancel_at_next_billing_date=True  # Positional argument
            )

            logger.info(
                f"Canceled subscription {subscription_id}",
                extra={'subscription_id': subscription_id}
            )
            return True

        except Exception as e:
            logger.error(
                f"Failed to cancel subscription: {str(e)}",
                exc_info=True,
                extra={'subscription_id': subscription_id}
            )
            raise

    def get_billing_portal_url(self, customer_id: str) -> str:
        """Get customer portal URL for managing subscription."""
        try:
            # Use positional argument (not keyword argument!)
            portal = self.client.customers.customer_portal.create(customer_id)

            logger.info(
                f"Generated billing portal URL",
                extra={'customer_id': customer_id}
            )

            return portal.link

        except Exception as e:
            logger.error(
                f"Failed to get portal URL: {str(e)}",
                exc_info=True,
                extra={'customer_id': customer_id}
            )
            raise


# Singleton instance
_dodo_client = None

def get_dodo_client() -> DodoPaymentsClient:
    """Get or create singleton DodoPayments client."""
    global _dodo_client
    if _dodo_client is None:
        _dodo_client = DodoPaymentsClient()
    return _dodo_client
```

**Key Learnings:**

1. **Always create customer BEFORE checkout**: DodoPayments needs customer_id to link payment to your user
2. **Use positional arguments**: SDK methods use positional args, not keyword args
3. **Field name differences**:
   - DodoPayments: `cancel_at_next_billing_date`
   - Stripe equivalent: `cancel_at_period_end`
4. **Single return_url**: DodoPayments uses one URL for both success and cancel
5. **Singleton pattern**: Reuse client instance across requests

### 3. Webhook Signature Verification

**`backend/subscriptions/utils.py`:**

```python
import hmac
import hashlib
import logging
from django.conf import settings
from django.http import HttpRequest

logger = logging.getLogger(__name__)


def verify_dodo_webhook(request: HttpRequest) -> bool:
    """
    Verify DodoPayments webhook signature (HMAC SHA256).

    Standard Webhooks specification:
    signature = HMAC_SHA256(secret, "webhook-id.webhook-timestamp.payload")

    SECURITY: In production, ALWAYS verify signatures!
    In dev with ngrok, signatures break due to request modification.
    """

    # Development bypass for ngrok (NEVER in production!)
    if getattr(settings, 'BYPASS_WEBHOOK_VERIFICATION', False):
        logger.warning(
            "⚠️  WEBHOOK SIGNATURE VERIFICATION BYPASSED (development mode)",
            extra={'webhook_id': request.headers.get('webhook-id')}
        )
        return True

    # Get required headers
    webhook_id = request.headers.get('webhook-id')
    webhook_timestamp = request.headers.get('webhook-timestamp')
    webhook_signature = request.headers.get('webhook-signature')

    if not all([webhook_id, webhook_timestamp, webhook_signature]):
        logger.warning("Webhook missing required headers")
        raise ValueError("Missing required webhook headers")

    if not settings.DODO_WEBHOOK_SECRET:
        logger.error("DODO_WEBHOOK_SECRET not configured")
        raise ValueError("Webhook secret not configured")

    try:
        # Construct signed message: "webhook-id.webhook-timestamp.payload"
        raw_body = request.body
        signed_message = f"{webhook_id}.{webhook_timestamp}.{raw_body.decode('utf-8')}"

        # Compute HMAC SHA256 signature
        expected_signature = hmac.new(
            settings.DODO_WEBHOOK_SECRET.encode('utf-8'),
            signed_message.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        # Extract signature (may have version prefix like "v1,abc123...")
        signature_value = webhook_signature
        if ',' in webhook_signature:
            signature_value = webhook_signature.split(',', 1)[1]

        # Constant-time comparison (security best practice)
        is_valid = hmac.compare_digest(expected_signature, signature_value)

        if is_valid:
            logger.info("✓ Webhook signature verified")
        else:
            logger.warning("✗ Webhook signature verification failed")

        return is_valid

    except Exception as e:
        logger.error(f"Error verifying webhook: {str(e)}", exc_info=True)
        return False


def parse_webhook_event(request: HttpRequest) -> dict:
    """Parse webhook event from request."""
    import json

    try:
        event_data = json.loads(request.body)

        event = {
            'type': event_data.get('type'),
            'data': event_data.get('data', {}),
            'id': request.headers.get('webhook-id'),
            'timestamp': request.headers.get('webhook-timestamp'),
        }

        logger.info(
            f"Parsed webhook: {event['type']}",
            extra={'event_id': event['id'], 'event_type': event['type']}
        )

        return event

    except json.JSONDecodeError as e:
        logger.error(f"Invalid webhook JSON: {str(e)}", exc_info=True)
        raise ValueError("Invalid JSON in webhook body")
```

**Key Learnings:**

1. **Standard Webhooks spec**: DodoPayments follows Standard Webhooks (HMAC SHA256)
2. **Signature format**: `"webhook-id.webhook-timestamp.payload"`
3. **Versioned signatures**: May have prefix like `"v1,signature"` - strip it
4. **Constant-time comparison**: Use `hmac.compare_digest()` to prevent timing attacks
5. **Ngrok breaks signatures**: Use bypass flag ONLY in development

### 4. Celery Webhook Processing

**`backend/subscriptions/tasks.py`:**

```python
import logging
from celery import shared_task
from django.utils import timezone
from datetime import datetime

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_webhook_event(self, webhook_id, event_type, event_data):
    """
    Process DodoPayments webhook asynchronously.

    Flow:
    1. Check if already processed (idempotency)
    2. Route to appropriate handler
    3. Mark as processed
    4. Retry with exponential backoff on failure
    """
    try:
        from .models import WebhookEvent

        # Get webhook record
        try:
            webhook_event = WebhookEvent.objects.get(webhook_id=webhook_id)
        except WebhookEvent.DoesNotExist:
            logger.error(f"Webhook {webhook_id} not found in database")
            return

        # Check idempotency
        if webhook_event.processed:
            logger.warning(f"Webhook {webhook_id} already processed")
            return

        # Route to handler
        if event_type == 'subscription.active':
            handle_subscription_active(event_data)

        elif event_type == 'subscription.plan_changed':
            handle_subscription_plan_changed(event_data)

        elif event_type in ['subscription.canceled', 'subscription.cancelled']:
            # Handle both American and British spelling!
            handle_subscription_canceled(event_data)

        elif event_type == 'subscription.renewed':
            handle_subscription_renewed(event_data)

        elif event_type == 'payment.succeeded':
            handle_payment_succeeded(event_data)

        elif event_type == 'payment.failed':
            handle_payment_failed(event_data)

        else:
            logger.warning(f"Unhandled event type: {event_type}")

        # Mark as processed
        webhook_event.processed = True
        webhook_event.processed_at = timezone.now()
        webhook_event.save(update_fields=['processed', 'processed_at'])

        logger.info(f"Successfully processed webhook {webhook_id}")

    except Exception as e:
        logger.error(
            f"Error processing webhook {webhook_id}: {str(e)}",
            exc_info=True
        )
        # Retry with exponential backoff: 60s, 120s, 240s
        raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))


def handle_subscription_active(data):
    """Handle subscription.active event - upgrade to Premium."""
    try:
        from .models import UserSubscription

        # Extract fields
        customer_data = data.get('customer', {})
        customer_id = customer_data.get('customer_id')
        subscription_id = data.get('subscription_id')  # NOT 'id'!

        if not customer_id or not subscription_id:
            logger.error("Missing customer_id or subscription_id")
            return

        # Find user
        try:
            subscription = UserSubscription.objects.get(dodo_customer_id=customer_id)
        except UserSubscription.DoesNotExist:
            logger.error(f"User not found for customer {customer_id}")
            return

        # Upgrade to Premium
        subscription.dodo_subscription_id = subscription_id
        subscription.upgrade_to_premium()

        # Update billing period
        subscription.current_period_start = parse_datetime(data.get('previous_billing_date'))
        subscription.current_period_end = parse_datetime(data.get('next_billing_date'))
        subscription.cancel_at_period_end = data.get('cancel_at_next_billing_date', False)
        subscription.save(update_fields=[
            'dodo_subscription_id',
            'current_period_start',
            'current_period_end',
            'cancel_at_period_end'
        ])

        logger.info(f"Activated Premium for user {subscription.user_id}")

    except Exception as e:
        logger.error(f"Error in subscription.active handler: {str(e)}", exc_info=True)
        raise


def handle_subscription_canceled(data):
    """Handle subscription.canceled/cancelled - downgrade to Free."""
    try:
        from .models import UserSubscription

        subscription_id = data.get('subscription_id')
        if not subscription_id:
            logger.error("Missing subscription_id")
            return

        try:
            subscription = UserSubscription.objects.get(dodo_subscription_id=subscription_id)
        except UserSubscription.DoesNotExist:
            logger.error(f"Subscription {subscription_id} not found")
            return

        # Downgrade to Free
        subscription.downgrade_to_free()

        logger.info(f"Downgraded user {subscription.user_id} to Free")

    except Exception as e:
        logger.error(f"Error in canceled handler: {str(e)}", exc_info=True)
        raise


def parse_datetime(dt_string):
    """Parse ISO 8601 datetime from DodoPayments."""
    if not dt_string:
        return None

    try:
        # Replace 'Z' with '+00:00' for proper parsing
        dt_string_normalized = dt_string.replace('Z', '+00:00')
        return datetime.fromisoformat(dt_string_normalized)
    except (ValueError, AttributeError) as e:
        logger.error(f"Failed to parse datetime: {dt_string}", exc_info=True)
        return None
```

**Key Learnings:**

1. **Field names differ**: DodoPayments uses `subscription_id` not `id`
2. **British spelling**: DodoPayments sends `subscription.cancelled` (double-l)
3. **Date field names**:
   - `previous_billing_date` = current period start
   - `next_billing_date` = current period end
4. **Idempotency check**: Always check if webhook already processed
5. **Retry logic**: Use exponential backoff for transient failures

### 5. API Views

**`backend/subscriptions/views.py`:**

```python
import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from .dodo_client import get_dodo_client
from .utils import verify_dodo_webhook, parse_webhook_event
from .models import WebhookEvent
from .tasks import process_webhook_event

logger = logging.getLogger(__name__)


class CreateCheckoutView(APIView):
    """Create DodoPayments checkout session."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            # Check if already Premium
            if request.user.subscription.tier == 'PREMIUM':
                return Response(
                    {'error': 'Already have Premium subscription', 'code': 'ALREADY_PREMIUM'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Get optional URLs from request
            success_url = request.data.get('success_url')
            cancel_url = request.data.get('cancel_url')

            # Create checkout session
            client = get_dodo_client()
            checkout_url = client.create_checkout_session(
                user=request.user,
                success_url=success_url,
                cancel_url=cancel_url
            )

            return Response({
                'checkout_url': checkout_url,
                'message': 'Checkout session created successfully'
            })

        except ValueError as e:
            logger.error(f"Configuration error: {str(e)}")
            return Response(
                {'error': str(e), 'code': 'CONFIGURATION_ERROR'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        except Exception as e:
            logger.error(f"Error creating checkout: {str(e)}", exc_info=True)
            return Response(
                {'error': 'Failed to create checkout session', 'code': 'CREATE_CHECKOUT_ERROR'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CancelSubscriptionView(APIView):
    """Cancel Premium subscription."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            subscription = request.user.subscription

            # Check if Premium
            if subscription.tier != 'PREMIUM':
                return Response(
                    {'error': 'No active Premium subscription', 'code': 'NOT_PREMIUM'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Check if has subscription ID
            if not subscription.dodo_subscription_id:
                return Response(
                    {'error': 'No subscription ID found', 'code': 'NO_SUBSCRIPTION_ID'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Cancel subscription
            client = get_dodo_client()
            client.cancel_subscription(subscription.dodo_subscription_id)

            # Update local status
            subscription.cancel_at_period_end = True
            subscription.save(update_fields=['cancel_at_period_end'])

            return Response({
                'message': 'Subscription will cancel at period end',
                'current_period_end': subscription.current_period_end
            })

        except Exception as e:
            logger.error(f"Error canceling subscription: {str(e)}", exc_info=True)
            return Response(
                {'error': 'Failed to cancel subscription', 'code': 'CANCEL_ERROR'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class BillingPortalView(APIView):
    """Get billing portal URL."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            subscription = request.user.subscription

            if not subscription.dodo_customer_id:
                return Response(
                    {'error': 'No customer ID found', 'code': 'NO_CUSTOMER_ID'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Get portal URL
            client = get_dodo_client()
            portal_url = client.get_billing_portal_url(subscription.dodo_customer_id)

            return Response({'portal_url': portal_url})

        except Exception as e:
            logger.error(f"Error getting portal URL: {str(e)}", exc_info=True)
            return Response(
                {'error': 'Failed to get billing portal', 'code': 'PORTAL_ERROR'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class WebhookView(APIView):
    """Handle DodoPayments webhook events."""
    permission_classes = [AllowAny]  # Webhooks don't have user auth

    def post(self, request):
        try:
            # Verify signature
            if not verify_dodo_webhook(request):
                logger.warning("Webhook signature verification failed")
                return Response(
                    {'error': 'Invalid signature'},
                    status=status.HTTP_401_UNAUTHORIZED
                )

            # Parse event
            event = parse_webhook_event(request)
            webhook_id = event['id']
            event_type = event['type']
            event_data = event['data']

            # Save to database (idempotency)
            webhook_event, created = WebhookEvent.objects.get_or_create(
                webhook_id=webhook_id,
                defaults={
                    'event_type': event_type,
                    'payload': event_data,
                    'processed': False
                }
            )

            if not created:
                logger.info(f"Webhook {webhook_id} already exists (duplicate)")
                return Response({'message': 'Webhook already processed'})

            # Process asynchronously with Celery
            process_webhook_event.delay(webhook_id, event_type, event_data)

            logger.info(f"Queued webhook {webhook_id} for processing")

            return Response({'message': 'Webhook received'})

        except Exception as e:
            logger.error(f"Error handling webhook: {str(e)}", exc_info=True)
            return Response(
                {'error': 'Webhook processing error'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
```

**Key Learnings:**

1. **Webhook endpoint is public**: Use `AllowAny` permission
2. **Return 200 OK fast**: Queue Celery task, don't process synchronously
3. **Idempotency check**: Use `get_or_create` to prevent duplicates
4. **Error codes**: Return structured error codes for frontend handling
5. **Security**: Always verify webhook signature before processing

---

## Frontend Implementation

### 1. API Client Hook

**`frontend/src/hooks/useSubscription.ts`:**

```typescript
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { toast } from 'sonner';

export const useCreateCheckout = () => {
  return useMutation({
    mutationFn: async (data: { success_url?: string; cancel_url?: string }) => {
      const response = await api.post('/subscriptions/create-checkout/', data);
      return response.data;
    },
    onSuccess: (data) => {
      // Redirect to DodoPayments checkout
      window.location.href = data.checkout_url;
    },
    onError: (error: any) => {
      const errorCode = error.response?.data?.code;

      if (errorCode === 'ALREADY_PREMIUM') {
        toast.error('You already have a Premium subscription');
      } else if (errorCode === 'CONFIGURATION_ERROR') {
        toast.error('Payment system error. Contact support.');
      } else {
        toast.error('Failed to create checkout session');
      }
    },
  });
};

export const useCancelSubscription = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async () => {
      const response = await api.post('/subscriptions/cancel/');
      return response.data;
    },
    onSuccess: (data) => {
      // Invalidate subscription data
      queryClient.invalidateQueries({ queryKey: ['subscription'] });
      queryClient.invalidateQueries({ queryKey: ['usage'] });

      toast.success(data.message, {
        description: data.current_period_end
          ? `Access until ${new Date(data.current_period_end).toLocaleDateString()}`
          : undefined,
      });
    },
    onError: (error: any) => {
      const errorCode = error.response?.data?.code;

      if (errorCode === 'NOT_PREMIUM') {
        toast.error('No active Premium subscription');
      } else {
        toast.error('Failed to cancel subscription');
      }
    },
  });
};

export const useBillingPortal = () => {
  return useMutation({
    mutationFn: async () => {
      const response = await api.get('/subscriptions/billing-portal/');
      return response.data;
    },
    onSuccess: (data) => {
      // Open in new tab
      window.open(data.portal_url, '_blank', 'noopener,noreferrer');
      toast.success('Opening billing portal...');
    },
    onError: (error: any) => {
      const errorCode = error.response?.data?.code;

      if (errorCode === 'NO_CUSTOMER_ID') {
        toast.error('No billing account found');
      } else {
        toast.error('Failed to access billing portal');
      }
    },
  });
};
```

### 2. Settings Page

**`frontend/src/pages/Settings.tsx`:**

```typescript
import { Button } from '@/components/ui/button';
import { useCreateCheckout, useCancelSubscription, useBillingPortal } from '@/hooks/useSubscription';

const Settings = () => {
  const createCheckout = useCreateCheckout();
  const cancelSubscription = useCancelSubscription();
  const getBillingPortal = useBillingPortal();

  const handleUpgrade = () => {
    createCheckout.mutate({
      success_url: `${window.location.origin}/checkout/success`,
      cancel_url: `${window.location.origin}/settings`,
    });
  };

  const handleCancel = () => {
    cancelSubscription.mutate();
  };

  const handleBillingPortal = () => {
    getBillingPortal.mutate();
  };

  return (
    <div>
      <Button onClick={handleUpgrade}>
        Upgrade to Premium
      </Button>

      <Button onClick={handleBillingPortal}>
        Manage Billing
      </Button>

      <Button onClick={handleCancel} variant="destructive">
        Cancel Subscription
      </Button>
    </div>
  );
};
```

### 3. Checkout Success Page

**`frontend/src/pages/CheckoutSuccess.tsx`:**

```typescript
import { useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';

const CheckoutSuccess = () => {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  useEffect(() => {
    // Invalidate subscription data to refetch
    queryClient.invalidateQueries({ queryKey: ['subscription'] });
    queryClient.invalidateQueries({ queryKey: ['usage'] });

    // Redirect after 5 seconds
    const timer = setTimeout(() => {
      navigate('/dashboard');
    }, 5000);

    return () => clearTimeout(timer);
  }, [queryClient, navigate]);

  return (
    <div>
      <h1>🎉 Payment Successful!</h1>
      <p>Your Premium subscription is now active.</p>
    </div>
  );
};
```

---

## Webhook Integration

### Event Types

| Event Type | Description | Handler |
|-----------|-------------|---------|
| `subscription.active` | Subscription activated after payment | Upgrade to Premium |
| `subscription.cancelled` | Subscription cancelled (British spelling!) | Downgrade to Free |
| `subscription.renewed` | Monthly billing cycle renewed | Update billing dates |
| `subscription.expired` | Subscription expired (failed payment) | Downgrade to Free |
| `payment.succeeded` | Payment processed successfully | Log event |
| `payment.failed` | Payment failed | Set status to PAST_DUE |

### Webhook Payload Structure

```json
{
  "type": "subscription.active",
  "data": {
    "subscription_id": "sub_abc123",
    "customer": {
      "customer_id": "cus_xyz789",
      "email": "user@example.com",
      "name": "Username"
    },
    "status": "active",
    "previous_billing_date": "2025-11-13T00:00:00Z",
    "next_billing_date": "2025-12-13T00:00:00Z",
    "cancel_at_next_billing_date": false
  }
}
```

### Webhook Headers

```
webhook-id: msg_abc123xyz
webhook-timestamp: 1700000000
webhook-signature: v1,a1b2c3d4e5f6...
```

---

## Common Issues & Solutions

### Issue 1: Webhook 400 Bad Request (Signature Verification Failed)

**Problem:** Webhooks return 400 error when using ngrok for local development.

**Cause:** Ngrok modifies requests, breaking HMAC signature verification.

**Solution:**
```python
# backend/config/settings/development.py
BYPASS_WEBHOOK_VERIFICATION = True  # Only for local dev!
```

**IMPORTANT:** NEVER set this to `True` in production!

---

### Issue 2: subscription.cancelled vs subscription.canceled

**Problem:** Webhook event `subscription.cancelled` (British spelling) not handled.

**Cause:** DodoPayments uses British spelling, but code only checked for American spelling.

**Solution:**
```python
# Handle both spellings
elif event_type in ['subscription.canceled', 'subscription.cancelled']:
    handle_subscription_canceled(event_data)
```

---

### Issue 3: TypeError: subscriptions.update() unexpected keyword argument

**Problem:**
```
TypeError: SubscriptionsResource.update() got an unexpected keyword argument 'cancel_at_period_end'
```

**Cause:**
1. DodoPayments uses `cancel_at_next_billing_date` not `cancel_at_period_end`
2. SDK uses positional arguments, not keyword arguments

**Solution:**
```python
# ❌ Wrong
self.client.subscriptions.update(
    subscription_id=subscription_id,
    cancel_at_period_end=True
)

# ✅ Correct
self.client.subscriptions.update(
    subscription_id,
    cancel_at_next_billing_date=True
)
```

---

### Issue 4: Missing subscription_id in webhook data

**Problem:** Cannot find subscription after payment.

**Cause:** DodoPayments uses `subscription_id` field, not `id`.

**Solution:**
```python
# ❌ Wrong
subscription_id = data.get('id')

# ✅ Correct
subscription_id = data.get('subscription_id')
```

---

### Issue 5: Customer portal method signature

**Problem:** `customer_portal.create()` fails with argument error.

**Cause:** SDK expects positional argument, not keyword argument.

**Solution:**
```python
# ❌ Wrong
portal = self.client.customers.customer_portal.create(customer_id=customer_id)

# ✅ Correct
portal = self.client.customers.customer_portal.create(customer_id)
```

---

### Issue 6: Duplicate webhook processing

**Problem:** Same webhook processed multiple times.

**Cause:** No idempotency check.

**Solution:**
```python
# Save webhook to database first
webhook_event, created = WebhookEvent.objects.get_or_create(
    webhook_id=webhook_id,
    defaults={'event_type': event_type, 'payload': event_data}
)

if not created:
    logger.info("Webhook already processed")
    return Response({'message': 'Already processed'})

# Then process in Celery task
if webhook_event.processed:
    return  # Skip if already processed
```

---

## Testing

### Local Development Testing

**1. Install ngrok:**
```bash
npm install -g ngrok
# or
brew install ngrok
```

**2. Start ngrok tunnel:**
```bash
ngrok http 8000
```

**3. Update ALLOWED_HOSTS:**
```python
# development.py
ALLOWED_HOSTS = ["localhost", "0.0.0.0", "127.0.0.1", "abc123.ngrok-free.app"]
```

**4. Configure DodoPayments webhook:**
- URL: `https://abc123.ngrok-free.app/api/subscriptions/webhook/`
- Copy signing secret to `DODO_WEBHOOK_SECRET`

**5. Enable bypass (dev only!):**
```python
# development.py
BYPASS_WEBHOOK_VERIFICATION = True
```

### Test Checklist

- [ ] Create checkout session
- [ ] Complete payment (use test card: `4242 4242 4242 4242`)
- [ ] Verify webhook received (check Celery logs)
- [ ] Verify user upgraded to Premium
- [ ] Test billing portal access
- [ ] Cancel subscription
- [ ] Verify webhook received for cancellation
- [ ] Verify `cancel_at_period_end = True`
- [ ] Test subscription renewal (wait for billing date)

### DodoPayments Test Cards

```
Success: 4242 4242 4242 4242
Decline: 4000 0000 0000 0002
Insufficient Funds: 4000 0000 0000 9995

CVC: Any 3 digits
Expiry: Any future date
ZIP: Any 5 digits
```

---

## Production Checklist

### Environment Variables

```bash
# .env.production
DODO_API_KEY=live_sk_xxx  # Live API key
DODO_WEBHOOK_SECRET=whsec_xxx  # Live webhook secret
DODO_ENVIRONMENT=live_mode  # IMPORTANT!
DODO_PREMIUM_PLAN_ID=prod_xxx  # Live product ID
BYPASS_WEBHOOK_VERIFICATION=False  # NEVER True in prod!
```

### Security

- [ ] Use live API keys (not test keys)
- [ ] Set `BYPASS_WEBHOOK_VERIFICATION=False`
- [ ] Enable HTTPS for webhook endpoint
- [ ] Verify webhook signatures
- [ ] Use environment variables (never hardcode secrets)
- [ ] Enable CORS only for your frontend domain
- [ ] Set `DEBUG=False`

### Webhook Configuration

- [ ] Update webhook URL to production domain
- [ ] Use HTTPS (required for production)
- [ ] Subscribe to all necessary events
- [ ] Test webhook delivery
- [ ] Monitor webhook logs

### Monitoring

- [ ] Set up error tracking (Sentry, Rollbar)
- [ ] Monitor Celery task failures
- [ ] Log all payment events
- [ ] Set up alerts for failed payments
- [ ] Monitor WebhookEvent table for unprocessed events

### Database

- [ ] Run migrations: `python manage.py migrate`
- [ ] Create indexes on `webhook_id`, `event_type`
- [ ] Set up database backups
- [ ] Monitor database performance

---

## Code Examples

### Example: Custom Pricing Plans

```python
# models.py
class PricingPlan(models.Model):
    name = models.CharField(max_length=50)  # "Basic", "Pro", "Enterprise"
    dodo_product_id = models.CharField(max_length=255)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    posts_limit = models.IntegerField()
    reminders_limit = models.IntegerField()

# views.py
class CreateCheckoutView(APIView):
    def post(self, request):
        plan_id = request.data.get('plan_id')
        plan = PricingPlan.objects.get(id=plan_id)

        client = get_dodo_client()
        checkout_url = client.create_checkout_session(
            user=request.user,
            product_id=plan.dodo_product_id
        )

        return Response({'checkout_url': checkout_url})
```

### Example: Upgrade/Downgrade Between Plans

```python
# views.py
class ChangePlanView(APIView):
    def post(self, request):
        new_plan_id = request.data.get('plan_id')
        new_plan = PricingPlan.objects.get(id=new_plan_id)

        subscription = request.user.subscription

        # Update subscription in DodoPayments
        client = get_dodo_client()
        client.client.subscriptions.update(
            subscription.dodo_subscription_id,
            product_id=new_plan.dodo_product_id
        )

        # Update local limits
        subscription.posts_limit = new_plan.posts_limit
        subscription.reminders_limit = new_plan.reminders_limit
        subscription.save()

        return Response({'message': 'Plan updated'})
```

### Example: One-Time Payments (Not Subscriptions)

```python
# For one-time purchases instead of recurring subscriptions
session = client.client.checkout_sessions.create(
    product_cart=[
        {
            "product_id": "prod_onetime_123",  # One-time product
            "quantity": 1,
        }
    ],
    customer={"customer_id": customer_id},
    return_url=success_url,
    payment_type="one_time"  # Not recurring
)
```

---

## Additional Resources

**DodoPayments:**
- Official Docs: https://docs.dodopayments.com
- Python SDK: https://github.com/dodopayments/python-sdk
- Dashboard: https://dashboard.dodopayments.com

**Standard Webhooks:**
- Specification: https://github.com/standard-webhooks/standard-webhooks

**Testing:**
- ngrok: https://ngrok.com
- Test Cards: https://docs.dodopayments.com/testing

---

## Summary

**Key Takeaways:**

1. ✅ Always create customer BEFORE checkout
2. ✅ Use positional arguments for SDK methods
3. ✅ Handle both `subscription.canceled` and `subscription.cancelled`
4. ✅ Verify webhook signatures (except dev with ngrok)
5. ✅ Implement idempotency with WebhookEvent model
6. ✅ Process webhooks asynchronously with Celery
7. ✅ Use structured error codes in API responses
8. ✅ Invalidate React Query cache after payment success
9. ✅ NEVER bypass webhook verification in production
10. ✅ Monitor and log all payment events

**This integration took ~2 days to build and debug. Use this guide to build it in ~2 hours next time!** 🚀

---

**Last Updated:** 2025-11-15
**Author:** Manish (with Claude's help)
**Project:** Savvitic - Reddit Saved Posts Manager
