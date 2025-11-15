# DodoPayments Quick Reference Cheat Sheet

**Quick lookup for common operations and gotchas.**

---

## Environment Setup

```bash
# .env
DODO_API_KEY=test_sk_xxx
DODO_WEBHOOK_SECRET=whsec_xxx
DODO_ENVIRONMENT=test_mode  # or live_mode
DODO_PREMIUM_PLAN_ID=prod_abc123
```

---

## SDK Method Signatures (Gotchas!)

### ❌ WRONG (Keyword Arguments)

```python
# DON'T DO THIS
client.subscriptions.update(
    subscription_id=sub_id,
    cancel_at_period_end=True
)

client.customers.customer_portal.create(customer_id=cust_id)
```

### ✅ CORRECT (Positional Arguments)

```python
# DO THIS
client.subscriptions.update(
    sub_id,  # Positional
    cancel_at_next_billing_date=True  # Correct field name!
)

client.customers.customer_portal.create(cust_id)  # Positional
```

---

## Field Name Differences

| DodoPayments | Stripe Equivalent | Usage |
|-------------|-------------------|-------|
| `subscription_id` | `id` | Main subscription ID field |
| `customer_id` | `customer` | Customer ID in objects |
| `cancel_at_next_billing_date` | `cancel_at_period_end` | Cancellation flag |
| `previous_billing_date` | `current_period_start` | Billing period start |
| `next_billing_date` | `current_period_end` | Billing period end |

---

## Event Type Spelling (CRITICAL!)

```python
# DodoPayments sends BRITISH spelling!
'subscription.cancelled'  # ← British (double-l)

# Handle BOTH spellings:
if event_type in ['subscription.canceled', 'subscription.cancelled']:
    handle_subscription_canceled(event_data)
```

---

## Common Code Snippets

### Create Checkout Session

```python
from subscriptions.dodo_client import get_dodo_client

client = get_dodo_client()
checkout_url = client.create_checkout_session(
    user=request.user,
    success_url="http://localhost:8080/checkout/success",
    cancel_url="http://localhost:8080/dashboard"
)
# Returns: "https://checkout.dodopayments.com/..."
```

### Cancel Subscription

```python
client = get_dodo_client()
client.cancel_subscription(subscription_id)  # Cancels at period end
```

### Get Billing Portal

```python
client = get_dodo_client()
portal_url = client.get_billing_portal_url(customer_id)
# Returns: "https://portal.dodopayments.com/..."
```

### Verify Webhook Signature

```python
from subscriptions.utils import verify_dodo_webhook

is_valid = verify_dodo_webhook(request)
if not is_valid:
    return Response({'error': 'Invalid signature'}, status=401)
```

---

## Webhook Event Handlers

```python
# Event routing in tasks.py
if event_type == 'subscription.active':
    handle_subscription_active(event_data)  # Upgrade to Premium

elif event_type in ['subscription.canceled', 'subscription.cancelled']:
    handle_subscription_canceled(event_data)  # Downgrade to Free

elif event_type == 'subscription.renewed':
    handle_subscription_renewed(event_data)  # Update billing dates

elif event_type == 'payment.succeeded':
    handle_payment_succeeded(event_data)  # Log success

elif event_type == 'payment.failed':
    handle_payment_failed(event_data)  # Mark as PAST_DUE
```

---

## Data Extraction Patterns

```python
# From webhook payload
data = event['data']

# Customer info
customer_data = data.get('customer', {})
customer_id = customer_data.get('customer_id')  # NOT 'id'!

# Subscription info
subscription_id = data.get('subscription_id')  # NOT 'id'!
status = data.get('status')

# Billing dates
start_date = data.get('previous_billing_date')  # ISO 8601 string
end_date = data.get('next_billing_date')  # ISO 8601 string

# Parse dates
from tasks import parse_datetime
start = parse_datetime(start_date)  # Handles 'Z' suffix
```

---

## Local Development with ngrok

```bash
# 1. Start ngrok
ngrok http 8000

# 2. Copy ngrok URL (e.g., abc123.ngrok-free.app)

# 3. Add to Django settings
ALLOWED_HOSTS = ["localhost", "abc123.ngrok-free.app"]
BYPASS_WEBHOOK_VERIFICATION = True  # DEV ONLY!

# 4. Update DodoPayments webhook URL
https://abc123.ngrok-free.app/api/subscriptions/webhook/

# 5. Copy webhook secret to .env
DODO_WEBHOOK_SECRET=whsec_xxx
```

---

## Frontend React Hooks

```typescript
// Create checkout
const createCheckout = useCreateCheckout();
createCheckout.mutate({
  success_url: `${window.location.origin}/checkout/success`,
  cancel_url: `${window.location.origin}/settings`,
});

// Cancel subscription
const cancelSubscription = useCancelSubscription();
cancelSubscription.mutate();

// Get billing portal
const getBillingPortal = useBillingPortal();
getBillingPortal.mutate();  // Opens in new tab
```

---

## Test Cards

```
Success: 4242 4242 4242 4242
Decline: 4000 0000 0000 0002
CVC: Any 3 digits
Expiry: Any future date
```

---

## Error Codes

```python
# Return structured errors
return Response(
    {
        'error': 'User-friendly message',
        'code': 'ERROR_CODE'  # For frontend handling
    },
    status=400
)

# Common codes:
'ALREADY_PREMIUM'         # User already has Premium
'NOT_PREMIUM'             # User trying to cancel Free tier
'NO_CUSTOMER_ID'          # Missing customer in DodoPayments
'NO_SUBSCRIPTION_ID'      # Missing subscription ID
'CONFIGURATION_ERROR'     # Missing API keys/config
```

---

## Idempotency Pattern

```python
# Save webhook first (prevents duplicates)
webhook_event, created = WebhookEvent.objects.get_or_create(
    webhook_id=webhook_id,
    defaults={
        'event_type': event_type,
        'payload': event_data,
        'processed': False
    }
)

if not created:
    return Response({'message': 'Already processed'})

# Check before processing in Celery
if webhook_event.processed:
    return  # Skip

# Process...

# Mark as processed
webhook_event.processed = True
webhook_event.processed_at = timezone.now()
webhook_event.save(update_fields=['processed', 'processed_at'])
```

---

## Common Errors & Fixes

### Signature Verification Failed (400)
**Cause:** Using ngrok
**Fix:** `BYPASS_WEBHOOK_VERIFICATION = True` (dev only!)

### subscription.cancelled not handled
**Cause:** British spelling
**Fix:** Handle both `canceled` and `cancelled`

### TypeError: unexpected keyword argument
**Cause:** Using keyword args
**Fix:** Use positional args

### subscription_id not found
**Cause:** Using `data.get('id')`
**Fix:** Use `data.get('subscription_id')`

### customer_portal.create() fails
**Cause:** Using keyword arg
**Fix:** Use positional: `create(customer_id)` not `create(customer_id=...)`

---

## Production Checklist

```bash
# Environment
DODO_API_KEY=live_sk_xxx  # ← Live key!
DODO_ENVIRONMENT=live_mode  # ← Live mode!
BYPASS_WEBHOOK_VERIFICATION=False  # ← CRITICAL!

# Security
✓ HTTPS webhook endpoint
✓ Verify signatures
✓ Use environment variables
✓ DEBUG=False
✓ Strong SECRET_KEY

# Monitoring
✓ Error tracking (Sentry)
✓ Celery task monitoring
✓ Webhook delivery logs
✓ Failed payment alerts
```

---

## Debugging Commands

```bash
# Check webhook events
python manage.py shell
>>> from subscriptions.models import WebhookEvent
>>> WebhookEvent.objects.filter(processed=False)

# Process stuck webhook manually
>>> from subscriptions.tasks import process_webhook_event
>>> process_webhook_event(webhook_id, event_type, event_data)

# List users and subscriptions
>>> from django.contrib.auth import get_user_model
>>> User = get_user_model()
>>> for u in User.objects.all():
...     print(f"{u.username}: {u.subscription.tier}")

# Delete test user
python manage.py delete_user <username> --force
```

---

## Quick Start (Copy-Paste Template)

```python
# 1. Install
pip install dodopayments

# 2. Settings
DODO_API_KEY = os.getenv('DODO_API_KEY')
DODO_WEBHOOK_SECRET = os.getenv('DODO_WEBHOOK_SECRET')
DODO_ENVIRONMENT = os.getenv('DODO_ENVIRONMENT', 'test_mode')

# 3. Client
from dodopayments import DodoPayments

client = DodoPayments(
    bearer_token=settings.DODO_API_KEY,
    environment=settings.DODO_ENVIRONMENT,
)

# 4. Create checkout
session = client.checkout_sessions.create(
    product_cart=[{"product_id": "prod_xxx", "quantity": 1}],
    customer={"customer_id": "cus_xxx"},
    return_url="http://localhost:8080/success"
)
checkout_url = session.checkout_url

# 5. Cancel subscription
client.subscriptions.update(
    "sub_xxx",  # Positional!
    cancel_at_next_billing_date=True  # Correct field name!
)
```

---

**Keep this cheat sheet handy when integrating DodoPayments!** 🚀

Last Updated: 2025-11-15
