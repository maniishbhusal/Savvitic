"""
Check why sync/import isn't working for a user.
Usage: python manage.py check_import_status <username>
"""

from django.core.management.base import BaseCommand, CommandError
from authentication.models import User
from posts.models import SavedPost, ImportJob


class Command(BaseCommand):
    help = 'Check import/sync status and diagnose issues'

    def add_arguments(self, parser):
        parser.add_argument('username', type=str, help='Username to check')

    def handle(self, *args, **options):
        username = options['username']

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            raise CommandError(f'User "{username}" does not exist')

        subscription = user.subscription
        posts_count = SavedPost.objects.filter(user=user, is_deleted=False).count()

        self.stdout.write(f"\n{'='*60}")
        self.stdout.write(self.style.SUCCESS(f'IMPORT STATUS CHECK: {username}'))
        self.stdout.write(f"{'='*60}\n")

        # User info
        self.stdout.write('User Information:')
        self.stdout.write(f'  Username: {user.username}')
        self.stdout.write(f'  Email: {user.email or "(not set)"}')
        self.stdout.write(f'  Email Verified: {user.email_verified}')
        self.stdout.write(f'  Has Reddit Auth: {user.has_reddit_auth}')
        if user.has_reddit_auth:
            self.stdout.write(f'  Reddit ID: {user.reddit_id}')
            self.stdout.write(f'  Reddit Token Expired: {user.is_reddit_token_expired}')

        # Subscription info
        self.stdout.write('\nSubscription:')
        self.stdout.write(f'  Tier: {subscription.tier}')
        self.stdout.write(f'  Posts Limit: {subscription.posts_limit}')
        self.stdout.write(f'  Posts in DB: {posts_count}')
        self.stdout.write(f'  Can Import More: {subscription.can_import_more_posts()}')

        if posts_count > subscription.posts_limit and subscription.tier == 'FREE':
            over = posts_count - subscription.posts_limit
            self.stdout.write(self.style.WARNING(f'  WARNING: Over limit by {over} posts'))

        # Import jobs
        recent_jobs = ImportJob.objects.filter(user=user).order_by('-created_at')[:5]

        self.stdout.write('\nRecent Import Jobs:')
        if recent_jobs.exists():
            for job in recent_jobs:
                status_color = self.style.SUCCESS if job.status == 'COMPLETED' else \
                              self.style.WARNING if job.status in ['PENDING', 'IN_PROGRESS'] else \
                              self.style.ERROR

                self.stdout.write(f'  Job #{job.id}:')
                self.stdout.write(status_color(f'    Status: {job.status}'))
                self.stdout.write(f'    Created: {job.created_at}')
                self.stdout.write(f'    Total Items: {job.total_items}')
                self.stdout.write(f'    Processed: {job.processed_items}')
                self.stdout.write(f'    Failed: {job.failed_items}')
                if job.error_message:
                    self.stdout.write(self.style.ERROR(f'    Error: {job.error_message}'))
                self.stdout.write('')
        else:
            self.stdout.write('  No import jobs found')

        # Blockers
        self.stdout.write('\n' + '='*60)
        self.stdout.write('SYNC BLOCKERS CHECK:')
        self.stdout.write('='*60 + '\n')

        blockers = []

        if not user.email_verified:
            blockers.append('EMAIL NOT VERIFIED - Import requires verified email')

        if not user.has_reddit_auth:
            blockers.append('NO REDDIT AUTH - User needs to connect Reddit account')

        if user.has_reddit_auth and user.is_reddit_token_expired:
            blockers.append('REDDIT TOKEN EXPIRED - User needs to reconnect Reddit')

        if not subscription.can_import_more_posts():
            blockers.append(f'OVER LIMIT - User has {posts_count} posts (limit: {subscription.posts_limit})')

        # Check for stuck jobs
        stuck_jobs = ImportJob.objects.filter(
            user=user,
            status__in=['PENDING', 'IN_PROGRESS']
        )
        if stuck_jobs.exists():
            blockers.append(f'STUCK JOB - Import job #{stuck_jobs.first().id} is still {stuck_jobs.first().status}')

        if blockers:
            self.stdout.write(self.style.ERROR('BLOCKERS FOUND:\n'))
            for i, blocker in enumerate(blockers, 1):
                self.stdout.write(self.style.ERROR(f'  {i}. {blocker}'))
        else:
            self.stdout.write(self.style.SUCCESS('NO BLOCKERS - Sync should work!'))

        # Solutions
        if blockers:
            self.stdout.write('\nRECOMMENDED ACTIONS:\n')

            if not user.email_verified:
                self.stdout.write('  - Verify email from Settings page')

            if not user.has_reddit_auth or user.is_reddit_token_expired:
                self.stdout.write('  - Reconnect Reddit account')

            if not subscription.can_import_more_posts():
                self.stdout.write('  - Delete some posts to get under limit')
                self.stdout.write('  - OR upgrade to PREMIUM for unlimited posts')

            if stuck_jobs.exists():
                self.stdout.write(f'  - Wait for job #{stuck_jobs.first().id} to complete')
                self.stdout.write('  - OR mark it as FAILED in Django admin')

        self.stdout.write(f"\n{'='*60}\n")
