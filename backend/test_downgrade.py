"""
Quick script to test subscription downgrade functionality.
Run with: python manage.py shell < test_downgrade.py

OR use Django shell:
python manage.py shell
>>> exec(open('test_downgrade.py').read())
"""

from authentication.models import User
from subscriptions.models import UserSubscription
from posts.models import SavedPost
from reminders.models import Reminder
from django.utils import timezone
from datetime import timedelta

# Get your test user (replace with your username)
username = input("Enter username to test downgrade: ")
user = User.objects.get(username=username)

print(f"\n=== Testing Downgrade for {user.username} ===\n")

# 1. Check current subscription
subscription = user.subscription
print(f"Current tier: {subscription.tier}")
print(f"Posts limit: {subscription.posts_limit}")
print(f"Reminders limit: {subscription.reminders_limit}")

# 2. Show current data counts
posts_count = SavedPost.objects.filter(user=user, is_deleted=False).count()
reminders_count = Reminder.objects.filter(user=user).count()
active_reminders = Reminder.objects.filter(user=user, is_active=True).count()

print(f"\nCurrent data:")
print(f"- Posts: {posts_count}")
print(f"- Total reminders: {reminders_count}")
print(f"- Active reminders: {active_reminders}")

# 3. If user is FREE tier, upgrade them first to PREMIUM
if subscription.tier == 'FREE':
    print("\n⚠️  User is FREE tier. Upgrading to PREMIUM first...")
    subscription.upgrade_to_premium()
    # Set DodoPayments test fields
    subscription.dodo_customer_id = 'test_customer'
    subscription.dodo_subscription_id = 'test_sub'
    subscription.save()
    print(f"✓ Upgraded to PREMIUM")

# 4. Create test data if needed
print("\n=== Creating test data (if needed) ===")

# Create test posts if less than 150
if posts_count < 150:
    print(f"Creating {150 - posts_count} test posts...")
    for i in range(150 - posts_count):
        SavedPost.objects.create(
            user=user,
            reddit_post_id=f'test_downgrade_{i}_{timezone.now().timestamp()}',
            title=f'Test Post for Downgrade Testing {i}',
            content='This is a test post to test downgrade functionality',
            url=f'https://reddit.com/r/test/test_{i}',
            subreddit='test',
            post_type='text',
            author='test_author',
            reddit_created_at=timezone.now()
        )
    print(f"✓ Created {150 - posts_count} test posts")

# Create test reminders if less than 5
if reminders_count < 5:
    print(f"Creating {5 - reminders_count} test reminders...")
    # Get or create a test post for reminders
    test_post = SavedPost.objects.filter(user=user, is_deleted=False).first()
    if not test_post:
        test_post = SavedPost.objects.create(
            user=user,
            reddit_post_id=f'test_reminder_post_{timezone.now().timestamp()}',
            title='Test Post for Reminder',
            url='https://reddit.com/r/test/reminder_post',
            subreddit='test',
            post_type='text',
            reddit_created_at=timezone.now()
        )

    for i in range(5 - reminders_count):
        Reminder.objects.create(
            user=user,
            post=test_post,
            reminder_date=timezone.now() + timedelta(days=i+1),
            message=f'Test reminder {i}',
            is_active=True,
            celery_task_id=f'test_task_{i}'  # Mock task ID
        )
    print(f"✓ Created {5 - reminders_count} test reminders")

# 5. Show updated counts
posts_count = SavedPost.objects.filter(user=user, is_deleted=False).count()
reminders_count = Reminder.objects.filter(user=user).count()
print(f"\nUpdated data before downgrade:")
print(f"- Posts: {posts_count}")
print(f"- Total reminders: {reminders_count}")

# 6. NOW TEST THE DOWNGRADE
print("\n=== TESTING DOWNGRADE ===")
confirm = input("Proceed with downgrade? (yes/no): ")

if confirm.lower() == 'yes':
    subscription.downgrade_to_free()
    print("✓ Downgrade completed!\n")

    # 7. Check results
    subscription.refresh_from_db()
    print(f"New tier: {subscription.tier}")
    print(f"New posts limit: {subscription.posts_limit}")
    print(f"New reminders limit: {subscription.reminders_limit}")

    # Check reminder states
    active_reminders = Reminder.objects.filter(user=user, is_active=True).count()
    inactive_reminders = Reminder.objects.filter(user=user, is_active=False).count()

    print(f"\nReminders after downgrade:")
    print(f"- Active: {active_reminders}")
    print(f"- Inactive: {inactive_reminders}")

    # Show which reminders are active (should be oldest one)
    active = Reminder.objects.filter(user=user, is_active=True)
    inactive = Reminder.objects.filter(user=user, is_active=False)

    if active.exists():
        print(f"\n✓ Active reminder(s):")
        for r in active:
            print(f"  - ID {r.id}: {r.post.title[:50]} (Created: {r.created_at})")

    if inactive.exists():
        print(f"\n⚠️  Inactive reminder(s):")
        for r in inactive:
            print(f"  - ID {r.id}: {r.post.title[:50]} (Created: {r.created_at})")

    # Test API visibility for posts
    print(f"\n=== Testing API Post Visibility ===")
    print(f"Total posts in DB: {posts_count}")
    print(f"Expected visible posts (FREE tier): {min(posts_count, 100)}")

    print("\n✅ DOWNGRADE TEST COMPLETE!")
    print("\nNext steps:")
    print("1. Check the Dashboard - you should see warning banners")
    print("2. Check Reminders page - inactive reminders should be grayed out")
    print("3. Try editing an inactive reminder - should get 403 error")
    print("4. Check excess-data API: GET /api/subscriptions/excess-data/")
else:
    print("❌ Downgrade cancelled")

print("\n=== Script Complete ===")
