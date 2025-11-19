"""
Django management command to test subscription downgrade.
Usage: python manage.py test_downgrade <username>
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from datetime import timedelta
from authentication.models import User
from posts.models import SavedPost
from reminders.models import Reminder


class Command(BaseCommand):
    help = 'Test subscription downgrade functionality for a user'

    def add_arguments(self, parser):
        parser.add_argument('username', type=str, help='Username to test downgrade')
        parser.add_argument(
            '--create-data',
            action='store_true',
            help='Create test posts and reminders if needed'
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Skip confirmation prompts'
        )

    def handle(self, *args, **options):
        username = options['username']
        create_data = options['create_data']
        force = options['force']

        # Get user
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            raise CommandError(f'User "{username}" does not exist')

        subscription = user.subscription

        self.stdout.write(f"\n{'='*60}")
        self.stdout.write(self.style.SUCCESS(f'Testing Downgrade for: {user.username}'))
        self.stdout.write(f"{'='*60}\n")

        # Show current state
        self.stdout.write(self.style.WARNING('Current State:'))
        self.stdout.write(f'  Tier: {subscription.tier}')
        self.stdout.write(f'  Posts Limit: {subscription.posts_limit}')
        self.stdout.write(f'  Reminders Limit: {subscription.reminders_limit}')

        posts_count = SavedPost.objects.filter(user=user, is_deleted=False).count()
        reminders_count = Reminder.objects.filter(user=user).count()
        active_reminders = Reminder.objects.filter(user=user, is_active=True).count()

        self.stdout.write(f'\n  Total Posts: {posts_count}')
        self.stdout.write(f'  Total Reminders: {reminders_count}')
        self.stdout.write(f'  Active Reminders: {active_reminders}\n')

        # Upgrade to PREMIUM if FREE
        if subscription.tier == 'FREE':
            self.stdout.write(self.style.WARNING('WARNING: User is FREE tier. Upgrading to PREMIUM first...'))
            subscription.upgrade_to_premium()
            # Set DodoPayments test fields
            subscription.dodo_customer_id = 'test_customer_id'
            subscription.dodo_subscription_id = 'test_sub_id'
            subscription.save()
            subscription.refresh_from_db()
            self.stdout.write(self.style.SUCCESS('SUCCESS: Upgraded to PREMIUM\n'))

        # Create test data if requested
        if create_data:
            self.stdout.write(self.style.WARNING('Creating test data...'))

            # Create 150 posts
            if posts_count < 150:
                count = 150 - posts_count
                self.stdout.write(f'  Creating {count} test posts...')
                for i in range(count):
                    SavedPost.objects.create(
                        user=user,
                        reddit_post_id=f'test_downgrade_{i}_{timezone.now().timestamp()}',
                        title=f'Test Post {i} for Downgrade Testing',
                        content='Test content',
                        url=f'https://reddit.com/r/test/post_{i}',
                        subreddit='test',
                        post_type='text',
                        author='test_author',
                        reddit_created_at=timezone.now()
                    )
                self.stdout.write(self.style.SUCCESS(f'  SUCCESS: Created {count} posts'))

            # Create 5 reminders
            if reminders_count < 5:
                count = 5 - reminders_count
                self.stdout.write(f'  Creating {count} test reminders...')

                # Get or create test post
                test_post = SavedPost.objects.filter(user=user, is_deleted=False).first()
                if not test_post:
                    test_post = SavedPost.objects.create(
                        user=user,
                        reddit_post_id=f'reminder_test_post_{timezone.now().timestamp()}',
                        title='Test Post for Reminders',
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
                        message=f'Test reminder {i}',
                        is_active=True,
                        celery_task_id=f'mock_task_{i}'
                    )
                self.stdout.write(self.style.SUCCESS(f'  SUCCESS: Created {count} reminders\n'))

            # Update counts
            posts_count = SavedPost.objects.filter(user=user, is_deleted=False).count()
            reminders_count = Reminder.objects.filter(user=user).count()

        # Show data before downgrade
        self.stdout.write(self.style.WARNING('Data Before Downgrade:'))
        self.stdout.write(f'  Posts: {posts_count}')
        self.stdout.write(f'  Reminders: {reminders_count}\n')

        # Confirm downgrade
        if not force:
            confirm = input('Proceed with downgrade? (yes/no): ')
            if confirm.lower() != 'yes':
                self.stdout.write(self.style.ERROR('❌ Downgrade cancelled'))
                return

        # Execute downgrade
        self.stdout.write(self.style.WARNING('Executing downgrade...'))
        subscription.downgrade_to_free()
        subscription.refresh_from_db()

        # Show results
        self.stdout.write(self.style.SUCCESS('\nSUCCESS: DOWNGRADE COMPLETE!\n'))

        self.stdout.write(self.style.SUCCESS('New Subscription State:'))
        self.stdout.write(f'  Tier: {subscription.tier}')
        self.stdout.write(f'  Posts Limit: {subscription.posts_limit}')
        self.stdout.write(f'  Reminders Limit: {subscription.reminders_limit}\n')

        # Check reminder states
        active = Reminder.objects.filter(user=user, is_active=True)
        inactive = Reminder.objects.filter(user=user, is_active=False)

        self.stdout.write(self.style.SUCCESS('Reminder States:'))
        self.stdout.write(f'  Active: {active.count()}')
        self.stdout.write(f'  Inactive: {inactive.count()}\n')

        if active.exists():
            self.stdout.write(self.style.SUCCESS('Active Reminders (should be oldest 1):'))
            for r in active:
                self.stdout.write(f'  [ACTIVE] ID {r.id}: {r.post.title[:40]} (Created: {r.created_at.date()})')

        if inactive.exists():
            self.stdout.write(self.style.WARNING('\nInactive Reminders:'))
            for r in inactive:
                self.stdout.write(f'  [INACTIVE] ID {r.id}: {r.post.title[:40]} (Created: {r.created_at.date()})')

        # Show expected behavior
        excess_posts = max(0, posts_count - 100)
        excess_reminders = max(0, reminders_count - 1)

        self.stdout.write(f"\n{'='*60}")
        self.stdout.write(self.style.SUCCESS('Expected Behavior:'))
        self.stdout.write(f"{'='*60}")
        self.stdout.write(f'\n1. Posts:')
        self.stdout.write(f'   - Total in DB: {posts_count}')
        self.stdout.write(f'   - Visible via API: 100 (most recent)')
        self.stdout.write(f'   - Archived: {excess_posts}')

        self.stdout.write(f'\n2. Reminders:')
        self.stdout.write(f'   - Total: {reminders_count}')
        self.stdout.write(f'   - Active: {active.count()} (oldest upcoming reminder)')
        self.stdout.write(f'   - Inactive: {inactive.count()} (disabled, tasks revoked)')

        self.stdout.write(f'\n3. UI Changes:')
        self.stdout.write('   - Dashboard shows orange warning banner for archived posts')
        self.stdout.write('   - Dashboard shows amber warning banner for inactive reminders')
        self.stdout.write('   - Reminders page shows inactive reminders grayed out')
        self.stdout.write('   - Cannot edit inactive reminders (403 error)')

        self.stdout.write(f'\n4. Test API Endpoint:')
        self.stdout.write('   GET /api/subscriptions/excess-data/')
        self.stdout.write('   Should return:')
        self.stdout.write(f'     - posts.excess: {excess_posts}')
        self.stdout.write(f'     - reminders.inactive: {excess_reminders}')

        self.stdout.write(f"\n{'='*60}")
        self.stdout.write(self.style.SUCCESS('SUCCESS: Test Complete!'))
        self.stdout.write(f"{'='*60}\n")
