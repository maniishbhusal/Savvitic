# Testing Subscription Downgrade Functionality

This guide explains how to test the subscription downgrade feature (PREMIUM → FREE) **without waiting for DodoPayments subscription expiry**.

## Overview

When a PREMIUM user's subscription is canceled, expires, or payment fails, the system:
1. Downgrades user to FREE tier
2. Soft-archives posts beyond 100 (hidden from API, kept in DB)
3. Disables excess reminders (keeps oldest 1 active, disables rest)
4. Revokes Celery tasks for disabled reminders
5. Shows warning banners in UI

## Testing Methods

### Method 1: Django Management Command (Recommended)

**Easiest and safest method.**

```bash
cd backend

# Test with your username
python manage.py test_downgrade <your-username>

# Automatically create test data (150 posts + 5 reminders)
python manage.py test_downgrade <your-username> --create-data

# Skip confirmation prompts
python manage.py test_downgrade <your-username> --create-data --force
```

**What it does:**
1. Shows current subscription state
2. Upgrades user to PREMIUM if FREE
3. Creates test data if requested (150 posts, 5 reminders)
4. Executes downgrade
5. Shows detailed before/after comparison
6. Lists active/inactive reminders
7. Provides verification steps

**Example output:**
```
============================================================
Testing Downgrade for: johndoe
============================================================

Current State:
  Tier: FREE
  Posts Limit: 100
  Reminders Limit: 1

  Total Posts: 25
  Total Reminders: 2
  Active Reminders: 2

⚠️  User is FREE tier. Upgrading to PREMIUM first...
✓ Upgraded to PREMIUM

Creating test data...
  Creating 125 test posts...
  ✓ Created 125 posts
  Creating 3 test reminders...
  ✓ Created 3 reminders

Data Before Downgrade:
  Posts: 150
  Reminders: 5

Proceed with downgrade? (yes/no): yes

Executing downgrade...

✅ DOWNGRADE COMPLETE!

New Subscription State:
  Tier: FREE
  Posts Limit: 100
  Reminders Limit: 1

Reminder States:
  Active: 1
  Inactive: 4

Active Reminders (should be oldest 1):
  ✓ ID 123: Test reminder 0 (Created: 2025-01-19)

Inactive Reminders:
  ⚠️  ID 124: Test reminder 1 (Created: 2025-01-19)
  ⚠️  ID 125: Test reminder 2 (Created: 2025-01-19)
  ⚠️  ID 126: Test reminder 3 (Created: 2025-01-19)
  ⚠️  ID 127: Test reminder 4 (Created: 2025-01-19)

============================================================
Expected Behavior:
============================================================

1. Posts:
   - Total in DB: 150
   - Visible via API: 100 (most recent)
   - Archived: 50

2. Reminders:
   - Total: 5
   - Active: 1 (oldest upcoming reminder)
   - Inactive: 4 (disabled, tasks revoked)

3. UI Changes:
   ✓ Dashboard shows orange warning banner for archived posts
   ✓ Dashboard shows amber warning banner for inactive reminders
   ✓ Reminders page shows inactive reminders grayed out
   ✓ Cannot edit inactive reminders (403 error)

4. Test API Endpoint:
   GET /api/subscriptions/excess-data/
   Should return:
     - posts.excess: 50
     - reminders.inactive: 4
```

---

### Method 2: Webhook Simulation Script

**Simulates DodoPayments webhook events.**

```bash
cd backend

# Run the webhook simulation script
python test_webhook_downgrade.py <your-username>

# With test data creation
python test_webhook_downgrade.py <your-username> --create-data
```

**Interactive prompts:**
1. Asks which webhook event to simulate:
   - `subscription.canceled` (user cancels)
   - `subscription.failed` (payment fails after retries)
   - `subscription.expired` (subscription expires)
2. Executes the downgrade
3. Shows detailed results

**What it simulates:**
- Exactly what happens when DodoPayments sends a webhook
- Updates subscription status (`canceled`, `past_due`, `expired`)
- Calls `subscription.downgrade_to_free()`
- Shows API response format

---

### Method 3: Django Shell (Manual Testing)

**Most flexible for custom scenarios.**

```bash
cd backend
python manage.py shell
```

```python
from authentication.models import User
from subscriptions.models import UserSubscription
from posts.models import SavedPost
from reminders.models import Reminder
from django.utils import timezone
from datetime import timedelta

# Get your user
user = User.objects.get(username='your-username')
subscription = user.subscription

# Check current state
print(f"Tier: {subscription.tier}")
print(f"Posts: {SavedPost.objects.filter(user=user, is_deleted=False).count()}")
print(f"Reminders: {Reminder.objects.filter(user=user).count()}")

# Upgrade to PREMIUM if needed
if subscription.tier == 'FREE':
    subscription.upgrade_to_premium()
    # Set DodoPayments test fields
    subscription.dodo_customer_id = 'test_customer'
    subscription.dodo_subscription_id = 'test_sub'
    subscription.save()
    print("Upgraded to PREMIUM")

# Create test posts (150 total)
for i in range(150):
    SavedPost.objects.create(
        user=user,
        reddit_post_id=f'test_{i}_{timezone.now().timestamp()}',
        title=f'Test Post {i}',
        url=f'https://reddit.com/r/test/post_{i}',
        subreddit='test',
        post_type='text',
        reddit_created_at=timezone.now()
    )

# Create test reminders (5 total)
test_post = SavedPost.objects.filter(user=user).first()
for i in range(5):
    Reminder.objects.create(
        user=user,
        post=test_post,
        reminder_date=timezone.now() + timedelta(days=i+1),
        message=f'Test reminder {i}',
        is_active=True,
        celery_task_id=f'test_task_{i}'
    )

# EXECUTE DOWNGRADE
subscription.downgrade_to_free()

# Check results
subscription.refresh_from_db()
print(f"\nNew tier: {subscription.tier}")
print(f"Active reminders: {Reminder.objects.filter(user=user, is_active=True).count()}")
print(f"Inactive reminders: {Reminder.objects.filter(user=user, is_active=False).count()}")

# See which reminders are active/inactive
active = Reminder.objects.filter(user=user, is_active=True)
inactive = Reminder.objects.filter(user=user, is_active=False)

print("\nActive:")
for r in active:
    print(f"  - ID {r.id}: {r.created_at}")

print("\nInactive:")
for r in inactive:
    print(f"  - ID {r.id}: {r.created_at}")
```

---

### Method 4: Direct Database Update (Quick Test)

**Fastest way to trigger downgrade without scripts.**

```bash
cd backend
python manage.py shell
```

```python
from authentication.models import User

# Get user and downgrade
user = User.objects.get(username='your-username')
user.subscription.downgrade_to_free()

# Done! Now check the frontend
```

---

## Verification Checklist

After running any test method, verify the following:

### ✅ Backend Verification

1. **Database State:**
   ```bash
   python manage.py shell
   ```
   ```python
   from authentication.models import User
   user = User.objects.get(username='your-username')

   # Should be FREE
   print(user.subscription.tier)  # 'FREE'

   # Should have 1 active, rest inactive
   from reminders.models import Reminder
   print(Reminder.objects.filter(user=user, is_active=True).count())  # 1
   print(Reminder.objects.filter(user=user, is_active=False).count())  # 4
   ```

2. **API Endpoint:**
   ```bash
   # Get auth token first
   curl -X GET http://localhost:8000/api/subscriptions/excess-data/ \
     -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
   ```

   Expected response:
   ```json
   {
     "posts": {
       "total": 150,
       "limit": 100,
       "excess": 50,
       "can_import": false,
       "visible": 100
     },
     "reminders": {
       "total": 5,
       "active": 1,
       "inactive": 4,
       "limit": 1,
       "excess": 4,
       "can_create": false
     }
   }
   ```

### ✅ Frontend Verification

1. **Dashboard (http://localhost:8080/dashboard):**
   - [ ] Orange warning banner appears: "X posts archived"
   - [ ] Shows: "Showing 100 of 150 posts (FREE tier limit)"
   - [ ] "Upgrade to Premium" button visible
   - [ ] Amber warning banner appears: "X reminders inactive"
   - [ ] Shows: "Only 1 reminder allowed on FREE tier"

2. **Reminders Page (http://localhost:8080/reminders):**
   - [ ] Inactive reminders are grayed out (reduced opacity)
   - [ ] "Inactive" badge visible on inactive reminders
   - [ ] Warning box shows: "This reminder is inactive due to FREE tier limits"
   - [ ] Edit button is disabled for inactive reminders
   - [ ] Active reminders still editable

3. **API Tests (Browser DevTools → Network):**
   - [ ] GET `/api/posts/` returns max 100 posts for FREE tier
   - [ ] PATCH `/api/reminders/{inactive_id}/` returns 403 Forbidden
   - [ ] Error response: `{"error": "...", "code": "INACTIVE_REMINDER"}`

---

## Testing Real DodoPayments Webhook (Optional)

If you want to test the actual webhook integration:

1. **Use ngrok to expose local server:**
   ```bash
   ngrok http 8000
   ```

2. **Update DodoPayments webhook URL:**
   - Go to DodoPayments dashboard
   - Set webhook URL to: `https://your-ngrok-url.ngrok.io/api/subscriptions/webhook/`

3. **Trigger webhook from DodoPayments:**
   - Cancel a test subscription in DodoPayments dashboard
   - DodoPayments will send `subscription.canceled` event
   - Your local server will receive it and trigger downgrade

4. **Check Django logs:**
   ```bash
   # Terminal running Django server should show:
   INFO: Webhook received: subscription.canceled
   INFO: Downgrading user <username> to FREE tier
   ```

---

## Common Test Scenarios

### Scenario 1: User with 200 posts, 10 reminders
```bash
python manage.py test_downgrade myuser --create-data
```

**Expected Result:**
- 100 posts visible, 100 archived
- 1 reminder active (oldest), 9 inactive
- Warning banners on Dashboard
- Inactive reminders grayed out

### Scenario 2: User with 50 posts, 0 reminders
```bash
python manage.py test_downgrade myuser
```

**Expected Result:**
- All 50 posts visible (under limit)
- No warning banners
- No reminder changes

### Scenario 3: User with 150 posts, 1 reminder
```bash
python manage.py test_downgrade myuser --create-data
```

**Expected Result:**
- 100 posts visible, 50 archived
- 1 reminder stays active (at limit)
- Only posts warning banner (no reminder warning)

---

## Cleanup After Testing

To reset user back to PREMIUM:

```bash
python manage.py shell
```

```python
from authentication.models import User
from reminders.models import Reminder

user = User.objects.get(username='your-username')

# Upgrade back to PREMIUM
user.subscription.upgrade_to_premium()
# Set DodoPayments fields if needed
user.subscription.dodo_customer_id = 'real_customer_id'  # Use real ID if exists
user.subscription.dodo_subscription_id = 'real_sub_id'
user.subscription.save()

# Re-activate all reminders
Reminder.objects.filter(user=user).update(is_active=True)

print("✓ User restored to PREMIUM with all reminders active")
```

To delete test data:

```python
from posts.models import SavedPost
from reminders.models import Reminder

# Delete test posts
SavedPost.objects.filter(
    user=user,
    subreddit='test'  # or other test criteria
).delete()

# Delete test reminders
Reminder.objects.filter(
    user=user,
    message__startswith='Test reminder'
).delete()
```

---

## Troubleshooting

### Issue: "User is already FREE tier"
**Solution:** The test script will automatically upgrade to PREMIUM first.

### Issue: "Not enough reminders to test"
**Solution:** Use `--create-data` flag to create 5 test reminders.

### Issue: "Celery tasks not being revoked"
**Solution:**
1. Check if Celery worker is running: `celery -A config worker -l info`
2. Check if `celery_task_id` is set on reminders
3. Mock task IDs are fine for testing (revoke will log warning but continue)

### Issue: "Posts still showing all 150 in frontend"
**Solution:**
1. Check if frontend is calling `/api/posts/` (not cached data)
2. Refresh browser
3. Clear React Query cache: `queryClient.clear()`

### Issue: "Warning banners not showing"
**Solution:**
1. Check if `excessData` query is enabled: `enabled: !!user`
2. Verify API endpoint: `GET /api/subscriptions/excess-data/`
3. Check browser console for errors

---

## Summary

You have **4 methods** to test downgrade without waiting:

1. **Management Command** (easiest): `python manage.py test_downgrade <username> --create-data`
2. **Webhook Script** (most realistic): `python test_webhook_downgrade.py <username> --create-data`
3. **Django Shell** (most flexible): Manual Python commands
4. **Direct Call** (fastest): `user.subscription.downgrade_to_free()`

**Recommended:** Use Method 1 (management command) for comprehensive testing with detailed output.

After testing, verify the UI changes in Dashboard and Reminders pages, and test the excess-data API endpoint.
