"""App configuration for subscriptions."""

from django.apps import AppConfig


class SubscriptionsConfig(AppConfig):
    """Configuration for subscriptions app."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'subscriptions'

    def ready(self):
        """Import signals when app is ready."""
        import subscriptions.signals  # noqa
