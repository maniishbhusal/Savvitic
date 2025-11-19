"""
Test DodoPayments webhook downgrade functionality without actual webhook.
This simulates what happens when DodoPayments sends subscription.canceled event.

Run with: python test_webhook_downgrade.py
(Make sure Django is set up with: import django; django.setup())
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')
django.setup()

from authentication.models import User
from subscriptions.models import UserSubscription
from posts.models import SavedPost
from reminders.models import Reminder
from django.utils import timezone
from datetime import timedelta


def test_webhook_downgrade(username: str, create_test_data: bool = False):
    """
    Simulate DodoPayments webhook triggering downgrade.

    Args:
        username: Username of user to test
        create_test_data: Whether to create test posts/reminders
    """

    print("\n" + "="*70)
    print("TESTING DODOPAYMENTS WEBHOOK DOWNGRADE SIMULATION")
    print("="*70 + "\n")

    # Get user
    try:
        user = User.objects.get(username=username)
    except User.DoesNotExist:
        print(f"❌ User '{username}' not found!")
        return

    subscription = user.subscription

    print(f"Testing for user: {user.username}")
    print(f"Current tier: {subscription.tier}")
    print(f"DodoPayments Customer ID: {subscription.dodo_customer_id}")
    print(f"DodoPayments Subscription ID: {subscription.dodo_subscription_id}")
    print(f"Subscription Status: {subscription.subscription_status}\n")

    # Step 1: Upgrade to PREMIUM if needed (simulating active subscription)
    if subscription.tier == 'FREE':
        print("⚠️  User is FREE tier. Setting up PREMIUM subscription first...")
        subscription.upgrade_to_premium()
        # Set DodoPayments test fields
        subscription.dodo_customer_id = f'cus_test_{user.id}'
        subscription.dodo_subscription_id = f'sub_test_{user.id}'
        subscription.save()
        print("✓ Simulated PREMIUM upgrade\n")

    # Step 2: Create test data if requested
    if create_test_data:
        print("Creating test data...\n")

        posts_count = SavedPost.objects.filter(user=user, is_deleted=False).count()
        if posts_count < 150:
            count = 150 - posts_count
            print(f"  Creating {count} test posts...")
            for i in range(count):
                SavedPost.objects.create(
                    user=user,
                    reddit_post_id=f'webhook_test_{i}_{timezone.now().timestamp()}',
                    title=f'Webhook Test Post {i}',
                    content='Content for webhook testing',
                    url=f'https://reddit.com/r/test/webhook_{i}',
                    subreddit='webhooktest',
                    post_type='text',
                    author='webhook_tester',
                    reddit_created_at=timezone.now()
                )
            print(f"  ✓ Created {count} posts\n")

        reminders_count = Reminder.objects.filter(user=user).count()
        if reminders_count < 5:
            count = 5 - reminders_count
            print(f"  Creating {count} test reminders...")

            test_post = SavedPost.objects.filter(user=user).first()
            if not test_post:
                test_post = SavedPost.objects.create(
                    user=user,
                    reddit_post_id=f'webhook_reminder_{timezone.now().timestamp()}',
                    title='Post for Webhook Reminder Test',
                    url='https://reddit.com/r/test/reminder',
                    subreddit='test',
                    post_type='text',
                    reddit_created_at=timezone.now()
                )

            for i in range(count):
                Reminder.objects.create(
                    user=user,
                    post=test_post,
                    reminder_date=timezone.now() + timedelta(days=i+1),
                    message=f'Webhook test reminder {i}',
                    is_active=True,
                    celery_task_id=f'webhook_task_{i}'
                )
            print(f"  ✓ Created {count} reminders\n")

    # Step 3: Show data before webhook
    posts_count = SavedPost.objects.filter(user=user, is_deleted=False).count()
    total_reminders = Reminder.objects.filter(user=user).count()
    active_reminders = Reminder.objects.filter(user=user, is_active=True).count()

    print("="*70)
    print("DATA BEFORE WEBHOOK EVENT")
    print("="*70)
    print(f"Posts: {posts_count}")
    print(f"Total Reminders: {total_reminders}")
    print(f"Active Reminders: {active_reminders}")
    print(f"Subscription Status: {subscription.subscription_status}\n")

    # Step 4: Simulate webhook events
    print("="*70)
    print("SIMULATING DODOPAYMENTS WEBHOOK EVENTS")
    print("="*70 + "\n")

    webhook_events = [
        'subscription.canceled',
        'subscription.failed',
        'subscription.expired'
    ]

    print("Choose webhook event to simulate:")
    for i, event in enumerate(webhook_events, 1):
        print(f"  {i}. {event}")

    choice = input("\nEnter choice (1-3) [default: 1]: ").strip() or '1'
    event_type = webhook_events[int(choice) - 1]

    print(f"\n🔔 Simulating webhook event: {event_type}")

    # This is what the webhook handler does in subscriptions/views.py
    if event_type in ['subscription.canceled', 'subscription.failed', 'subscription.expired']:
        print(f"   → Calling subscription.downgrade_to_free()...")

        # Update subscription status first (like webhook does)
        if event_type == 'subscription.canceled':
            subscription.subscription_status = 'canceled'
        elif event_type == 'subscription.failed':
            subscription.subscription_status = 'past_due'
        elif event_type == 'subscription.expired':
            subscription.subscription_status = 'expired'

        subscription.save()

        # NOW TRIGGER THE DOWNGRADE (this is the key part we're testing)
        subscription.downgrade_to_free()

        print("   ✓ Downgrade executed\n")

    # Step 5: Show results
    subscription.refresh_from_db()
    active_after = Reminder.objects.filter(user=user, is_active=True).count()
    inactive_after = Reminder.objects.filter(user=user, is_active=False).count()

    print("="*70)
    print("RESULTS AFTER WEBHOOK")
    print("="*70)
    print(f"\nSubscription:")
    print(f"  Tier: {subscription.tier}")
    print(f"  Status: {subscription.subscription_status}")
    print(f"  Posts Limit: {subscription.posts_limit}")
    print(f"  Reminders Limit: {subscription.reminders_limit}")

    print(f"\nPosts:")
    print(f"  Total in DB: {posts_count}")
    print(f"  Visible via API: {min(posts_count, 100)} (FREE tier limit)")
    print(f"  Archived: {max(0, posts_count - 100)}")

    print(f"\nReminders:")
    print(f"  Total: {total_reminders}")
    print(f"  Active: {active_after} (should be {min(total_reminders, 1)})")
    print(f"  Inactive: {inactive_after} (should be {max(0, total_reminders - 1)})")

    # Show active/inactive reminders
    active_list = Reminder.objects.filter(user=user, is_active=True).order_by('created_at')
    inactive_list = Reminder.objects.filter(user=user, is_active=False).order_by('created_at')

    if active_list.exists():
        print(f"\n✓ Active Reminders (oldest {subscription.reminders_limit}):")
        for r in active_list:
            print(f"    ID {r.id}: {r.post.title[:40]} (Created: {r.created_at.date()})")

    if inactive_list.exists():
        print(f"\n⚠️  Inactive Reminders (Celery tasks revoked):")
        for r in inactive_list:
            print(f"    ID {r.id}: {r.post.title[:40]} (Created: {r.created_at.date()})")

    # Step 6: Verification steps
    print("\n" + "="*70)
    print("VERIFICATION STEPS")
    print("="*70)
    print("\n1. Check Dashboard (http://localhost:8080/dashboard):")
    print("   ✓ Should see orange banner: 'X posts archived'")
    print("   ✓ Should see amber banner: 'X reminders inactive'")

    print("\n2. Check Reminders Page (http://localhost:8080/reminders):")
    print("   ✓ Inactive reminders should be grayed out")
    print("   ✓ Should show 'Inactive' badge")
    print("   ✓ Edit button should be disabled")

    print("\n3. Test API Endpoints:")
    print("   GET /api/subscriptions/excess-data/")
    print("   Expected response:")
    print(f"""   {{
     "posts": {{
       "total": {posts_count},
       "limit": 100,
       "excess": {max(0, posts_count - 100)},
       "visible": {min(posts_count, 100)}
     }},
     "reminders": {{
       "total": {total_reminders},
       "active": {active_after},
       "inactive": {inactive_after},
       "limit": 1,
       "excess": {max(0, total_reminders - 1)}
     }}
   }}""")

    print("\n4. Try editing inactive reminder:")
    if inactive_list.exists():
        inactive_id = inactive_list.first().id
        print(f"   PATCH /api/reminders/{inactive_id}/")
        print("   Expected: 403 Forbidden with error code 'INACTIVE_REMINDER'")

    print("\n" + "="*70)
    print("✅ WEBHOOK SIMULATION COMPLETE!")
    print("="*70 + "\n")


if __name__ == '__main__':
    import sys

    if len(sys.argv) < 2:
        print("Usage: python test_webhook_downgrade.py <username> [--create-data]")
        print("\nExample:")
        print("  python test_webhook_downgrade.py myusername")
        print("  python test_webhook_downgrade.py myusername --create-data")
        sys.exit(1)

    username = sys.argv[1]
    create_data = '--create-data' in sys.argv

    test_webhook_downgrade(username, create_data)
