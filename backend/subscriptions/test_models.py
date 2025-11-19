"""Tests for subscriptions models."""

import pytest
from django.contrib.auth import get_user_model

User = get_user_model()


@pytest.mark.django_db
class TestUserSubscription:
    """Test cases for UserSubscription model."""

    def test_create_subscription_with_defaults(self, user):
        """Test creating subscription with default values."""
        subscription = user.subscription

        assert subscription.tier == 'FREE'
        assert subscription.posts_limit == 100
        assert subscription.reminders_limit == 1
        assert subscription.posts_count == 0
        assert subscription.reminders_count == 0
        assert subscription.subscription_status == 'ACTIVE'

    def test_can_import_more_posts_free_tier_within_limit(self, user):
        """Test FREE tier user can import when within limit."""
        subscription = user.subscription
        subscription.posts_count = 50
        subscription.posts_limit = 100
        subscription.save()

        assert subscription.can_import_more_posts() is True
        assert subscription.can_import_more_posts(count=50) is True

    def test_can_import_more_posts_free_tier_at_limit(self, user):
        """Test FREE tier user cannot import when at limit."""
        subscription = user.subscription
        subscription.posts_count = 100
        subscription.posts_limit = 100
        subscription.save()

        assert subscription.can_import_more_posts() is False

    def test_can_import_more_posts_free_tier_over_limit(self, user):
        """Test FREE tier user cannot import when over limit."""
        subscription = user.subscription
        subscription.posts_count = 99
        subscription.posts_limit = 100
        subscription.save()

        assert subscription.can_import_more_posts(count=2) is False

    def test_can_import_more_posts_premium_tier(self, user):
        """Test PREMIUM tier user can always import."""
        subscription = user.subscription
        subscription.tier = 'PREMIUM'
        subscription.posts_limit = -1
        subscription.posts_count = 1000
        subscription.save()

        assert subscription.can_import_more_posts() is True
        assert subscription.can_import_more_posts(count=1000) is True

    def test_can_create_reminder_free_tier_within_limit(self, user):
        """Test FREE tier user can create reminder when within limit."""
        subscription = user.subscription
        subscription.reminders_count = 0
        subscription.reminders_limit = 1
        subscription.save()

        assert subscription.can_create_reminder() is True

    def test_can_create_reminder_free_tier_at_limit(self, user):
        """Test FREE tier user cannot create reminder when at limit."""
        from reminders.models import Reminder
        from posts.models import SavedPost
        from django.utils import timezone

        subscription = user.subscription
        subscription.reminders_limit = 1
        subscription.save()

        # Create a saved post for the reminder
        post = SavedPost.objects.create(
            user=user,
            reddit_post_id='test123',
            title='Test Post',
            url='https://reddit.com/r/test/test123',
            subreddit='test',
            post_type='link',
            reddit_created_at=timezone.now()
        )

        # Create 1 active reminder (at limit)
        Reminder.objects.create(
            user=user,
            post=post,
            reminder_date=timezone.now() + timezone.timedelta(days=1),
            is_active=True
        )

        assert subscription.can_create_reminder() is False

    def test_can_create_reminder_premium_tier(self, user):
        """Test PREMIUM tier user can always create reminders."""
        subscription = user.subscription
        subscription.tier = 'PREMIUM'
        subscription.reminders_limit = -1
        subscription.reminders_count = 100
        subscription.save()

        assert subscription.can_create_reminder() is True

    def test_increment_posts_count(self, user):
        """Test incrementing posts count."""
        subscription = user.subscription
        subscription.posts_count = 0
        subscription.save()

        subscription.increment_posts_count()
        assert subscription.posts_count == 1

        subscription.increment_posts_count(count=5)
        assert subscription.posts_count == 6

    def test_increment_reminders_count(self, user):
        """Test incrementing reminders count."""
        subscription = user.subscription
        subscription.reminders_count = 0
        subscription.save()

        subscription.increment_reminders_count()
        assert subscription.reminders_count == 1

    def test_decrement_reminders_count(self, user):
        """Test decrementing reminders count."""
        subscription = user.subscription
        subscription.reminders_count = 3
        subscription.save()

        subscription.decrement_reminders_count()
        assert subscription.reminders_count == 2

    def test_decrement_reminders_count_at_zero(self, user):
        """Test decrementing reminders count doesn't go negative."""
        subscription = user.subscription
        subscription.reminders_count = 0
        subscription.save()

        subscription.decrement_reminders_count()
        assert subscription.reminders_count == 0

    def test_get_usage_percentage_free_tier(self, user):
        """Test usage percentage calculation for FREE tier."""
        subscription = user.subscription
        subscription.posts_count = 75
        subscription.posts_limit = 100
        subscription.reminders_count = 1
        subscription.reminders_limit = 1
        subscription.save()

        stats = subscription.get_usage_percentage()

        assert stats['posts_percentage'] == 75.0
        assert stats['reminders_percentage'] == 100.0
        assert stats['is_premium'] is False

    def test_get_usage_percentage_premium_tier(self, user):
        """Test usage percentage calculation for PREMIUM tier."""
        subscription = user.subscription
        subscription.tier = 'PREMIUM'
        subscription.posts_count = 500
        subscription.posts_limit = -1
        subscription.reminders_count = 10
        subscription.reminders_limit = -1
        subscription.save()

        stats = subscription.get_usage_percentage()

        assert stats['posts_percentage'] == 0
        assert stats['reminders_percentage'] == 0
        assert stats['is_premium'] is True

    def test_upgrade_to_premium(self, user):
        """Test upgrading user to PREMIUM tier."""
        subscription = user.subscription
        subscription.tier = 'FREE'
        subscription.posts_limit = 100
        subscription.reminders_limit = 1
        subscription.save()

        subscription.upgrade_to_premium()

        assert subscription.tier == 'PREMIUM'
        assert subscription.posts_limit == -1
        assert subscription.reminders_limit == -1
        assert subscription.subscription_status == 'ACTIVE'

    def test_downgrade_to_free(self, user):
        """Test downgrading user to FREE tier."""
        subscription = user.subscription
        subscription.tier = 'PREMIUM'
        subscription.posts_limit = -1
        subscription.reminders_limit = -1
        subscription.dodo_subscription_id = 'sub_123'
        subscription.save()

        subscription.downgrade_to_free()

        assert subscription.tier == 'FREE'
        assert subscription.posts_limit == 100
        assert subscription.reminders_limit == 1
        assert subscription.subscription_status == 'ACTIVE'
        assert subscription.dodo_subscription_id is None
        assert subscription.cancel_at_period_end is False

    def test_str_representation(self, user):
        """Test string representation of subscription."""
        subscription = user.subscription

        assert str(subscription) == f"{user.username} - FREE"
