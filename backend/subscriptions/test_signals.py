"""Tests for subscriptions signals."""

import pytest
from django.contrib.auth import get_user_model
from subscriptions.models import UserSubscription

User = get_user_model()


@pytest.mark.django_db
class TestSubscriptionSignals:
    """Test cases for subscription signal handlers."""

    def test_user_subscription_auto_created_on_user_creation(self):
        """Test that UserSubscription is automatically created when User is created."""
        # Create a new user
        user = User.objects.create_user(
            username='newuser',
            email='newuser@example.com',
            password='testpass123'
        )

        # Check that subscription was auto-created
        assert hasattr(user, 'subscription')
        subscription = user.subscription

        assert subscription.user == user
        assert subscription.tier == 'FREE'
        assert subscription.posts_limit == 100
        assert subscription.reminders_limit == 1
        assert subscription.posts_count == 0
        assert subscription.reminders_count == 0

    def test_subscription_not_created_on_user_update(self, user):
        """Test that subscription is not duplicated on user update."""
        # Get the original subscription
        original_subscription = user.subscription

        # Update the user
        user.email = 'updated@example.com'
        user.save()

        # Check that subscription is the same
        user.refresh_from_db()
        assert user.subscription.id == original_subscription.id

    def test_multiple_users_get_separate_subscriptions(self):
        """Test that each user gets their own subscription."""
        user1 = User.objects.create_user(
            username='user1',
            email='user1@example.com',
            password='testpass123'
        )
        user2 = User.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='testpass123'
        )

        assert user1.subscription != user2.subscription
        assert user1.subscription.user == user1
        assert user2.subscription.user == user2
