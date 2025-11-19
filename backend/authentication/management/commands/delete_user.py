"""
Django management command to delete a user and all associated data.
Usage: python manage.py delete_user <username>
"""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from authentication.models import User
from posts.models import SavedPost
from reminders.models import Reminder
from tags.models import Tag
from subscriptions.models import UserSubscription


class Command(BaseCommand):
    help = 'Delete a user and all associated data from the database'

    def add_arguments(self, parser):
        parser.add_argument('username', type=str, help='Username of the user to delete')
        parser.add_argument(
            '--force',
            action='store_true',
            help='Skip confirmation prompt'
        )

    def handle(self, *args, **options):
        username = options['username']
        force = options['force']

        # Get user
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            raise CommandError(f'User "{username}" does not exist')

        # Show what will be deleted
        posts_count = SavedPost.objects.filter(user=user).count()
        reminders_count = Reminder.objects.filter(user=user).count()
        tags_count = Tag.objects.filter(user=user).count()
        subscription = UserSubscription.objects.filter(user=user).first()

        self.stdout.write(f"\n{'='*60}")
        self.stdout.write(self.style.WARNING(f'DELETE USER: {username}'))
        self.stdout.write(f"{'='*60}\n")

        self.stdout.write('User Information:')
        self.stdout.write(f'  Username: {user.username}')
        self.stdout.write(f'  Email: {user.email or "(not set)"}')
        self.stdout.write(f'  Email Verified: {user.email_verified}')
        self.stdout.write(f'  Reddit ID: {user.reddit_id or "(not connected)"}')
        self.stdout.write(f'  Date Joined: {user.date_joined}')

        if subscription:
            self.stdout.write(f'\nSubscription:')
            self.stdout.write(f'  Tier: {subscription.tier}')
            self.stdout.write(f'  Status: {subscription.subscription_status}')
            self.stdout.write(f'  DodoPayments Customer ID: {subscription.dodo_customer_id or "(none)"}')
            self.stdout.write(f'  DodoPayments Subscription ID: {subscription.dodo_subscription_id or "(none)"}')

        self.stdout.write(f'\nAssociated Data:')
        self.stdout.write(f'  Posts: {posts_count}')
        self.stdout.write(f'  Reminders: {reminders_count}')
        self.stdout.write(f'  Tags: {tags_count}')

        # Confirm deletion
        if not force:
            self.stdout.write(self.style.WARNING('\nWARNING: This action is IRREVERSIBLE!'))
            self.stdout.write('All user data including posts, reminders, tags, and subscription will be permanently deleted.')
            confirm = input('\nType the username to confirm deletion: ')

            if confirm != username:
                self.stdout.write(self.style.ERROR('\nDeletion cancelled (username mismatch)'))
                return

        # Delete user and all associated data
        try:
            with transaction.atomic():
                # Django's CASCADE will handle related objects (posts, reminders, tags, subscription)
                # But let's be explicit for clarity
                deleted_posts = SavedPost.objects.filter(user=user).delete()[0]
                deleted_reminders = Reminder.objects.filter(user=user).delete()[0]
                deleted_tags = Tag.objects.filter(user=user).delete()[0]
                if subscription:
                    subscription.delete()

                # Delete the user
                user.delete()

            # Show success message
            self.stdout.write(f"\n{'='*60}")
            self.stdout.write(self.style.SUCCESS('SUCCESS: User deleted successfully!'))
            self.stdout.write(f"{'='*60}\n")

            self.stdout.write('Deleted:')
            self.stdout.write(f'  User: {username}')
            self.stdout.write(f'  Posts: {deleted_posts}')
            self.stdout.write(f'  Reminders: {deleted_reminders}')
            self.stdout.write(f'  Tags: {deleted_tags}')
            if subscription:
                self.stdout.write(f'  Subscription: 1')

            self.stdout.write(f"\n{'='*60}")
            self.stdout.write(self.style.SUCCESS(f'User "{username}" and all associated data have been permanently deleted.'))
            self.stdout.write(f"{'='*60}\n")

        except Exception as e:
            self.stdout.write(self.style.ERROR(f'\nERROR: Failed to delete user: {str(e)}'))
            raise CommandError(f'Failed to delete user: {str(e)}')
