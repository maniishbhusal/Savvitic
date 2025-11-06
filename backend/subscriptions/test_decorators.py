"""Tests for subscription limit decorators."""

import pytest
from django.http import HttpRequest
from subscriptions.decorators import require_posts_limit, require_reminders_limit
from subscriptions.exceptions import UsageLimitExceeded
from subscriptions.models import UserSubscription


@pytest.mark.django_db
class TestRequirePostsLimitDecorator:
    """Test cases for @require_posts_limit decorator."""

    def test_allows_execution_when_within_limit(self, user):
        """Test decorator allows execution when user is within limit."""
        subscription = user.subscription
        subscription.posts_count = 50
        subscription.posts_limit = 100
        subscription.save()

        @require_posts_limit
        def my_view(request):
            return "Success"

        request = HttpRequest()
        request.user = user

        result = my_view(request)
        assert result == "Success"

    def test_raises_exception_when_at_limit(self, user):
        """Test decorator raises exception when user is at limit."""
        subscription = user.subscription
        subscription.posts_count = 100
        subscription.posts_limit = 100
        subscription.save()

        @require_posts_limit
        def my_view(request):
            return "Success"

        request = HttpRequest()
        request.user = user

        with pytest.raises(UsageLimitExceeded) as exc_info:
            my_view(request)

        assert exc_info.value.limit_type == 'posts'

    def test_allows_premium_user(self, user):
        """Test decorator allows PREMIUM users."""
        subscription = user.subscription
        subscription.tier = 'PREMIUM'
        subscription.posts_count = 10000
        subscription.posts_limit = -1
        subscription.save()

        @require_posts_limit
        def my_view(request):
            return "Success"

        request = HttpRequest()
        request.user = user

        result = my_view(request)
        assert result == "Success"

    def test_raises_exception_when_over_limit(self, user):
        """Test decorator raises exception when user exceeds limit."""
        # Set subscription over limit
        subscription = user.subscription
        subscription.posts_count = 101
        subscription.posts_limit = 100
        subscription.save()

        @require_posts_limit
        def my_view(request):
            return "Success"

        request = HttpRequest()
        request.user = user

        with pytest.raises(UsageLimitExceeded):
            my_view(request)


@pytest.mark.django_db
class TestRequireRemindersLimitDecorator:
    """Test cases for @require_reminders_limit decorator."""

    def test_allows_execution_when_within_limit(self, user):
        """Test decorator allows execution when user is within limit."""
        subscription = user.subscription
        subscription.reminders_count = 0
        subscription.reminders_limit = 1
        subscription.save()

        @require_reminders_limit
        def my_view(request):
            return "Success"

        request = HttpRequest()
        request.user = user

        result = my_view(request)
        assert result == "Success"

    def test_raises_exception_when_at_limit(self, user):
        """Test decorator raises exception when user is at limit."""
        subscription = user.subscription
        subscription.reminders_count = 1
        subscription.reminders_limit = 1
        subscription.save()

        @require_reminders_limit
        def my_view(request):
            return "Success"

        request = HttpRequest()
        request.user = user

        with pytest.raises(UsageLimitExceeded) as exc_info:
            my_view(request)

        assert exc_info.value.limit_type == 'reminders'

    def test_allows_premium_user(self, user):
        """Test decorator allows PREMIUM users."""
        subscription = user.subscription
        subscription.tier = 'PREMIUM'
        subscription.reminders_count = 100
        subscription.reminders_limit = -1
        subscription.save()

        @require_reminders_limit
        def my_view(request):
            return "Success"

        request = HttpRequest()
        request.user = user

        result = my_view(request)
        assert result == "Success"

    def test_raises_exception_when_over_limit(self, user):
        """Test decorator raises exception when user exceeds limit."""
        # Set subscription over limit
        subscription = user.subscription
        subscription.reminders_count = 2
        subscription.reminders_limit = 1
        subscription.save()

        @require_reminders_limit
        def my_view(request):
            return "Success"

        request = HttpRequest()
        request.user = user

        with pytest.raises(UsageLimitExceeded):
            my_view(request)
