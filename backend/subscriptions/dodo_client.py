"""
DodoPayments API client for handling subscription billing operations.

This module provides a wrapper around the DodoPayments Python SDK
for creating checkout sessions, managing customers, and handling subscriptions.
"""

import logging
from typing import Dict, Any, Optional
from django.conf import settings
from dodopayments import DodoPayments

logger = logging.getLogger(__name__)


class DodoPaymentsClient:
    """
    Client for interacting with the DodoPayments API.

    Provides methods for:
    - Creating checkout sessions for subscription payments
    - Managing customer records
    - Canceling subscriptions
    - Retrieving billing portal URLs
    """

    def __init__(self):
        """
        Initialize the DodoPayments client with credentials from settings.

        Raises:
            ValueError: If required API credentials are not configured
        """
        if not settings.DODO_API_KEY:
            raise ValueError("DODO_API_KEY is not configured in settings")

        if not settings.DODO_WEBHOOK_SECRET:
            logger.warning("DODO_WEBHOOK_SECRET is not configured - webhook verification will fail")

        self.client = DodoPayments(
            bearer_token=settings.DODO_API_KEY,
            environment=settings.DODO_ENVIRONMENT,
        )

        logger.info(
            f"Initialized DodoPayments client in {settings.DODO_ENVIRONMENT} mode"
        )

    def create_customer(self, user) -> Dict[str, Any]:
        """
        Create a customer in DodoPayments.

        Args:
            user: Django User instance with verified email

        Returns:
            Dict containing customer data with 'id' field

        Raises:
            ValueError: If user email is not set or not verified
            Exception: If customer creation fails
        """
        try:
            # Require verified email for DodoPayments customer creation
            if not user.email:
                raise ValueError("User must have an email address to create DodoPayments customer")

            if not user.email_verified:
                raise ValueError("User email must be verified to create DodoPayments customer")

            customer = self.client.customers.create(
                email=user.email,
                name=user.username,
            )

            logger.info(
                f"Created DodoPayments customer for user {user.id}",
                extra={'user_id': user.id, 'customer_id': customer.customer_id}
            )

            return {
                'id': customer.customer_id,
                'email': user.email,
                'name': user.username,
            }

        except Exception as e:
            logger.error(
                f"Failed to create DodoPayments customer: {str(e)}",
                exc_info=True,
                extra={'user_id': user.id}
            )
            raise

    def create_checkout_session(
        self,
        user,
        product_id: Optional[str] = None,
        success_url: Optional[str] = None,
        cancel_url: Optional[str] = None
    ) -> str:
        """
        Create a checkout session for subscription payment.

        Args:
            user: Django User instance
            product_id: DodoPayments product ID (defaults to DODO_PREMIUM_PLAN_ID from settings)
            success_url: URL to redirect after successful payment
            cancel_url: URL to redirect if payment is canceled

        Returns:
            str: Checkout URL for the user to complete payment

        Raises:
            ValueError: If product_id is not provided and not configured
            Exception: If checkout session creation fails
        """
        try:
            # Use provided product_id or fall back to settings
            product_id = product_id or settings.DODO_PREMIUM_PLAN_ID
            if not product_id:
                raise ValueError("DODO_PREMIUM_PLAN_ID is not configured and no product_id provided")

            # IMPORTANT: Create or get customer BEFORE checkout
            # This ensures we can link the payment to the correct Savvitic user
            # The customer_id is stored in user.subscription.dodo_customer_id
            subscription = user.subscription

            if not subscription.dodo_customer_id:
                # Create new customer in DodoPayments
                customer_data = self.create_customer(user)
                subscription.dodo_customer_id = customer_data['id']
                subscription.save(update_fields=['dodo_customer_id'])

                logger.info(
                    f"Created DodoPayments customer {customer_data['id']} for user {user.id}",
                    extra={'user_id': user.id, 'customer_id': customer_data['id']}
                )

            customer_id = subscription.dodo_customer_id

            # Set default URL if not provided
            # DodoPayments uses a single return_url for both success and cancel
            if not success_url:
                success_url = f"{settings.FRONTEND_URL}/checkout/success"

            return_url = success_url

            # Create checkout session with pre-created customer
            # This links the checkout to our specific Savvitic user
            session = self.client.checkout_sessions.create(
                product_cart=[
                    {
                        "product_id": product_id,
                        "quantity": 1,
                    }
                ],
                customer={"customer_id": customer_id},
                return_url=return_url,
            )

            logger.info(
                f"Created checkout session for user {user.id}",
                extra={
                    'user_id': user.id,
                    'session_id': session.session_id,
                    'product_id': product_id
                }
            )

            return session.checkout_url

        except Exception as e:
            logger.error(
                f"Failed to create checkout session: {str(e)}",
                exc_info=True,
                extra={'user_id': user.id, 'product_id': product_id}
            )
            raise

    def cancel_subscription(self, subscription_id: str) -> bool:
        """
        Cancel a subscription in DodoPayments.

        Sets the subscription to cancel at the end of the current billing period.

        Args:
            subscription_id: DodoPayments subscription ID

        Returns:
            bool: True if cancellation was successful

        Raises:
            Exception: If subscription cancellation fails
        """
        try:
            # Use subscriptions.update() with cancel_at_next_billing_date flag
            # DodoPayments uses 'cancel_at_next_billing_date' not 'cancel_at_period_end'
            self.client.subscriptions.update(
                subscription_id,
                cancel_at_next_billing_date=True
            )

            logger.info(
                f"Canceled DodoPayments subscription (set to cancel at next billing date)",
                extra={'subscription_id': subscription_id}
            )

            return True

        except Exception as e:
            logger.error(
                f"Failed to cancel subscription: {str(e)}",
                exc_info=True,
                extra={'subscription_id': subscription_id}
            )
            raise

    def get_billing_portal_url(self, customer_id: str) -> str:
        """
        Get the billing portal URL for a customer to manage their subscription.

        Args:
            customer_id: DodoPayments customer ID

        Returns:
            str: URL to the billing portal

        Raises:
            Exception: If portal URL retrieval fails
        """
        try:
            # Create customer portal session
            # Use positional argument as per official DodoPayments documentation
            portal = self.client.customers.customer_portal.create(customer_id)

            logger.info(
                f"Generated billing portal URL",
                extra={'customer_id': customer_id}
            )

            return portal.link

        except Exception as e:
            logger.error(
                f"Failed to get billing portal URL: {str(e)}",
                exc_info=True,
                extra={'customer_id': customer_id}
            )
            raise


# Singleton instance
_dodo_client = None


def get_dodo_client() -> DodoPaymentsClient:
    """
    Get or create a singleton instance of DodoPaymentsClient.

    Returns:
        DodoPaymentsClient: Initialized client instance
    """
    global _dodo_client
    if _dodo_client is None:
        _dodo_client = DodoPaymentsClient()
    return _dodo_client
