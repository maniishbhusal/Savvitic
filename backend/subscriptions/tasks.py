"""
Celery tasks for DodoPayments webhook processing.

Handles asynchronous processing of subscription lifecycle events.
"""

import logging
from celery import shared_task
from django.utils import timezone
from datetime import datetime

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_webhook_event(self, webhook_id, event_type, event_data):
    """
    Process DodoPayments webhook event asynchronously.

    This task is triggered after webhook signature verification and
    handles the actual business logic for each event type.

    Args:
        self: Celery task instance (for retry functionality)
        webhook_id: Unique webhook identifier for idempotency tracking
        event_type: Event type (e.g., 'subscription.active')
        event_data: Event payload data from DodoPayments

    Flow:
        1. Retrieve webhook event from database
        2. Check if already processed (idempotency)
        3. Route to appropriate event handler
        4. Mark webhook as processed
        5. Handle errors with exponential backoff retry
    """
    try:
        from .models import WebhookEvent, UserSubscription

        # Get webhook event record
        try:
            webhook_event = WebhookEvent.objects.get(webhook_id=webhook_id)
        except WebhookEvent.DoesNotExist:
            logger.error(f"Webhook event {webhook_id} not found in database")
            return

        # Check if already processed (idempotency)
        if webhook_event.processed:
            logger.warning(
                f"Webhook {webhook_id} already processed",
                extra={'webhook_id': webhook_id, 'event_type': event_type}
            )
            return

        # Route to appropriate event handler
        if event_type == 'subscription.active':
            handle_subscription_active(event_data)

        elif event_type == 'subscription.plan_changed':
            handle_subscription_plan_changed(event_data)

        elif event_type in ['subscription.canceled', 'subscription.cancelled']:
            # Handle both American (canceled) and British (cancelled) spelling
            handle_subscription_canceled(event_data)

        elif event_type == 'subscription.renewed':
            handle_subscription_renewed(event_data)

        elif event_type == 'subscription.on_hold':
            handle_subscription_on_hold(event_data)

        elif event_type == 'subscription.failed':
            handle_subscription_failed(event_data)

        elif event_type == 'subscription.expired':
            handle_subscription_expired(event_data)

        elif event_type == 'payment.succeeded':
            handle_payment_succeeded(event_data)

        elif event_type == 'payment.failed':
            handle_payment_failed(event_data)

        else:
            logger.warning(
                f"Unhandled event type: {event_type}",
                extra={'webhook_id': webhook_id, 'event_type': event_type}
            )

        # Mark webhook as processed
        webhook_event.processed = True
        webhook_event.processed_at = timezone.now()
        webhook_event.save(update_fields=['processed', 'processed_at'])

        logger.info(
            f"Successfully processed webhook {webhook_id}",
            extra={'webhook_id': webhook_id, 'event_type': event_type}
        )

    except Exception as e:
        logger.error(
            f"Error processing webhook {webhook_id}: {str(e)}",
            exc_info=True,
            extra={'webhook_id': webhook_id, 'event_type': event_type}
        )
        # Retry with exponential backoff: 60s, 120s, 240s
        raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))


def handle_subscription_active(data):
    """
    Handle subscription.active and subscription.created events.

    Triggered when user completes payment and subscription is activated.
    Upgrades user from FREE to PREMIUM tier.

    Args:
        data: Event payload containing subscription details
    """
    try:
        from .models import UserSubscription

        # Extract customer_id from nested customer object
        customer_data = data.get('customer', {})
        customer_id = customer_data.get('customer_id')

        # DodoPayments uses 'subscription_id' field, not 'id'
        subscription_id = data.get('subscription_id')

        # Check subscription status
        status = data.get('status', '').lower()

        if not customer_id or not subscription_id:
            logger.error(
                "Missing customer_id or subscription_id in event data",
                extra={'data_keys': list(data.keys())}
            )
            return

        # Find user by Dodo customer ID
        try:
            subscription = UserSubscription.objects.get(dodo_customer_id=customer_id)
        except UserSubscription.DoesNotExist:
            logger.error(
                f"User not found for customer_id: {customer_id}",
                extra={'customer_id': customer_id}
            )
            return

        # Only activate if subscription status is active or pending
        # (pending is normal for subscriptions awaiting first payment)
        if status not in ['active', 'pending']:
            logger.warning(
                f"Subscription {subscription_id} has status '{status}', not activating",
                extra={'subscription_id': subscription_id, 'status': status}
            )
            return

        # Upgrade to Premium
        subscription.dodo_subscription_id = subscription_id
        subscription.upgrade_to_premium()

        # Map DodoPayments billing date fields to our fields
        # previous_billing_date = start of current period
        # next_billing_date = end of current period
        subscription.current_period_start = parse_datetime(data.get('previous_billing_date'))
        subscription.current_period_end = parse_datetime(data.get('next_billing_date'))
        subscription.cancel_at_period_end = data.get('cancel_at_next_billing_date', False)
        subscription.save(update_fields=[
            'dodo_subscription_id',
            'current_period_start',
            'current_period_end',
            'cancel_at_period_end'
        ])

        logger.info(
            f"Activated Premium subscription for user {subscription.user_id}",
            extra={
                'user_id': subscription.user_id,
                'subscription_id': subscription_id,
                'customer_id': customer_id,
                'status': status
            }
        )

    except Exception as e:
        logger.error(
            f"Error handling subscription.active: {str(e)}",
            exc_info=True
        )
        raise


def handle_subscription_plan_changed(data):
    """
    Handle subscription.plan_changed event.

    Triggered when subscription plan changes (upgrade/downgrade).
    Updates subscription metadata and may change tier.

    Args:
        data: Event payload containing updated subscription details
    """
    try:
        from .models import UserSubscription

        # DodoPayments uses 'subscription_id' field, not 'id'
        subscription_id = data.get('subscription_id')

        if not subscription_id:
            logger.error("Missing subscription_id in event data")
            return

        try:
            subscription = UserSubscription.objects.get(dodo_subscription_id=subscription_id)
        except UserSubscription.DoesNotExist:
            logger.error(
                f"Subscription not found: {subscription_id}",
                extra={'subscription_id': subscription_id}
            )
            return

        # Update billing period and cancellation status
        # Map DodoPayments billing date fields
        subscription.current_period_start = parse_datetime(data.get('previous_billing_date'))
        subscription.current_period_end = parse_datetime(data.get('next_billing_date'))
        subscription.cancel_at_period_end = data.get('cancel_at_next_billing_date', False)
        subscription.save(update_fields=[
            'current_period_start',
            'current_period_end',
            'cancel_at_period_end',
            'updated_at'
        ])

        logger.info(
            f"Updated subscription {subscription_id} for user {subscription.user_id}",
            extra={'user_id': subscription.user_id, 'subscription_id': subscription_id}
        )

    except Exception as e:
        logger.error(
            f"Error handling subscription.plan_changed: {str(e)}",
            exc_info=True
        )
        raise


def handle_subscription_canceled(data):
    """
    Handle subscription.canceled event.

    Triggered when subscription is canceled and billing period has ended.
    Downgrades user from PREMIUM to FREE tier.

    Args:
        data: Event payload containing canceled subscription details
    """
    try:
        from .models import UserSubscription

        # DodoPayments uses 'subscription_id' field, not 'id'
        subscription_id = data.get('subscription_id')

        if not subscription_id:
            logger.error("Missing subscription_id in event data")
            return

        try:
            subscription = UserSubscription.objects.get(dodo_subscription_id=subscription_id)
        except UserSubscription.DoesNotExist:
            logger.error(
                f"Subscription not found: {subscription_id}",
                extra={'subscription_id': subscription_id}
            )
            return

        # Downgrade to Free tier
        subscription.downgrade_to_free()

        logger.info(
            f"Downgraded user {subscription.user_id} to Free tier",
            extra={
                'user_id': subscription.user_id,
                'subscription_id': subscription_id
            }
        )

    except Exception as e:
        logger.error(
            f"Error handling subscription.canceled: {str(e)}",
            exc_info=True
        )
        raise


def handle_subscription_renewed(data):
    """
    Handle subscription.renewed event.

    Triggered when subscription billing cycle renews (monthly payment succeeded).
    Updates billing period for the new cycle.

    Args:
        data: Event payload containing renewed subscription details
    """
    try:
        from .models import UserSubscription

        # DodoPayments uses 'subscription_id' field, not 'id'
        subscription_id = data.get('subscription_id')

        if not subscription_id:
            logger.error("Missing subscription_id in event data")
            return

        try:
            subscription = UserSubscription.objects.get(dodo_subscription_id=subscription_id)
        except UserSubscription.DoesNotExist:
            logger.error(
                f"Subscription not found: {subscription_id}",
                extra={'subscription_id': subscription_id}
            )
            return

        # Update billing period for new cycle
        # Map DodoPayments billing date fields
        subscription.current_period_start = parse_datetime(data.get('previous_billing_date'))
        subscription.current_period_end = parse_datetime(data.get('next_billing_date'))
        subscription.subscription_status = 'ACTIVE'
        subscription.cancel_at_period_end = False
        subscription.save(update_fields=[
            'current_period_start',
            'current_period_end',
            'subscription_status',
            'cancel_at_period_end',
            'updated_at'
        ])

        logger.info(
            f"Renewed subscription {subscription_id} for user {subscription.user_id}",
            extra={'user_id': subscription.user_id, 'subscription_id': subscription_id}
        )

    except Exception as e:
        logger.error(
            f"Error handling subscription.renewed: {str(e)}",
            exc_info=True
        )
        raise


def handle_subscription_on_hold(data):
    """
    Handle subscription.on_hold event.

    Triggered when subscription is put on hold (e.g., payment issue but not yet failed).
    Maintains PREMIUM tier but marks status as ON_HOLD for monitoring.

    Args:
        data: Event payload containing subscription details
    """
    try:
        from .models import UserSubscription

        subscription_id = data.get('id')

        if not subscription_id:
            logger.error("Missing subscription_id in event data")
            return

        try:
            subscription = UserSubscription.objects.get(dodo_subscription_id=subscription_id)
            subscription.subscription_status = 'PAST_DUE'  # Using PAST_DUE as closest match
            subscription.save(update_fields=['subscription_status', 'updated_at'])

            logger.warning(
                f"Subscription {subscription_id} put on hold for user {subscription.user_id}",
                extra={'user_id': subscription.user_id, 'subscription_id': subscription_id}
            )

        except UserSubscription.DoesNotExist:
            logger.error(
                f"Subscription not found: {subscription_id}",
                extra={'subscription_id': subscription_id}
            )

    except Exception as e:
        logger.error(
            f"Error handling subscription.on_hold: {str(e)}",
            exc_info=True
        )
        raise


def handle_subscription_failed(data):
    """
    Handle subscription.failed event.

    Triggered when subscription payment has permanently failed.
    Downgrades user from PREMIUM to FREE tier.

    Args:
        data: Event payload containing subscription details
    """
    try:
        from .models import UserSubscription

        subscription_id = data.get('id')

        if not subscription_id:
            logger.error("Missing subscription_id in event data")
            return

        try:
            subscription = UserSubscription.objects.get(dodo_subscription_id=subscription_id)

            # Downgrade to Free tier
            subscription.downgrade_to_free()

            logger.warning(
                f"Subscription {subscription_id} failed - downgraded user {subscription.user_id} to Free",
                extra={'user_id': subscription.user_id, 'subscription_id': subscription_id}
            )

        except UserSubscription.DoesNotExist:
            logger.error(
                f"Subscription not found: {subscription_id}",
                extra={'subscription_id': subscription_id}
            )

    except Exception as e:
        logger.error(
            f"Error handling subscription.failed: {str(e)}",
            exc_info=True
        )
        raise


def handle_subscription_expired(data):
    """
    Handle subscription.expired event.

    Triggered when subscription has expired (end of billing period without renewal).
    Downgrades user from PREMIUM to FREE tier.

    Args:
        data: Event payload containing subscription details
    """
    try:
        from .models import UserSubscription

        subscription_id = data.get('id')

        if not subscription_id:
            logger.error("Missing subscription_id in event data")
            return

        try:
            subscription = UserSubscription.objects.get(dodo_subscription_id=subscription_id)

            # Downgrade to Free tier
            subscription.downgrade_to_free()
            subscription.subscription_status = 'EXPIRED'
            subscription.save(update_fields=['subscription_status'])

            logger.info(
                f"Subscription {subscription_id} expired - downgraded user {subscription.user_id} to Free",
                extra={'user_id': subscription.user_id, 'subscription_id': subscription_id}
            )

        except UserSubscription.DoesNotExist:
            logger.error(
                f"Subscription not found: {subscription_id}",
                extra={'subscription_id': subscription_id}
            )

    except Exception as e:
        logger.error(
            f"Error handling subscription.expired: {str(e)}",
            exc_info=True
        )
        raise


def handle_payment_succeeded(data):
    """
    Handle payment.succeeded event.

    Triggered when a payment is successfully processed.
    Currently logs the event; can be extended to store payment records.

    Args:
        data: Event payload containing payment details
    """
    payment_id = data.get('id')
    amount = data.get('amount', 0)
    subscription_id = data.get('subscription_id')

    logger.info(
        f"Payment succeeded: {payment_id}",
        extra={
            'payment_id': payment_id,
            'amount': amount,
            'subscription_id': subscription_id
        }
    )

    # Optional: Store payment records in database
    # PaymentRecord.objects.create(...)


def handle_payment_failed(data):
    """
    Handle payment.failed event.

    Triggered when a payment attempt fails (card declined, insufficient funds, etc.).
    Sets subscription status to PAST_DUE.

    Args:
        data: Event payload containing payment failure details
    """
    try:
        from .models import UserSubscription

        subscription_id = data.get('subscription_id')
        payment_id = data.get('id')
        failure_reason = data.get('failure_reason', 'Unknown')

        if not subscription_id:
            logger.warning("Payment failed but no subscription_id provided")
            return

        try:
            subscription = UserSubscription.objects.get(dodo_subscription_id=subscription_id)
            subscription.subscription_status = 'PAST_DUE'
            subscription.save(update_fields=['subscription_status', 'updated_at'])

            logger.warning(
                f"Payment failed for subscription {subscription_id}",
                extra={
                    'user_id': subscription.user_id,
                    'subscription_id': subscription_id,
                    'payment_id': payment_id,
                    'failure_reason': failure_reason
                }
            )

            # Optional: Send notification email to user about payment failure
            # send_payment_failed_email.delay(subscription.user_id)

        except UserSubscription.DoesNotExist:
            logger.error(
                f"Subscription not found for failed payment: {subscription_id}",
                extra={'subscription_id': subscription_id, 'payment_id': payment_id}
            )

    except Exception as e:
        logger.error(
            f"Error handling payment.failed: {str(e)}",
            exc_info=True
        )
        raise


def parse_datetime(dt_string):
    """
    Parse ISO 8601 datetime string from DodoPayments.

    Args:
        dt_string: ISO 8601 formatted datetime string

    Returns:
        datetime: Parsed datetime object, or None if parsing fails

    Examples:
        "2025-11-13T12:00:00Z" -> datetime(2025, 11, 13, 12, 0, 0, tzinfo=UTC)
        "2025-11-13T12:00:00+00:00" -> datetime(2025, 11, 13, 12, 0, 0, tzinfo=UTC)
    """
    if not dt_string:
        return None

    try:
        # Replace 'Z' with '+00:00' for proper timezone parsing
        dt_string_normalized = dt_string.replace('Z', '+00:00')
        return datetime.fromisoformat(dt_string_normalized)
    except (ValueError, AttributeError) as e:
        logger.error(
            f"Failed to parse datetime: {dt_string}",
            exc_info=True,
            extra={'datetime_string': dt_string}
        )
        return None
