"""API views for subscriptions app."""

import logging
from django.conf import settings
from django.db import transaction
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiResponse

from authentication.permissions import IsEmailVerified
from .models import UserSubscription, WebhookEvent
from .serializers import (
    UserSubscriptionSerializer,
    UsageStatsSerializer,
    CreateCheckoutRequestSerializer,
    CreateCheckoutResponseSerializer,
    BillingPortalResponseSerializer,
)

logger = logging.getLogger(__name__)


class UsageStatsView(APIView):
    """
    GET /api/subscriptions/usage/

    Get current usage statistics and limits for the authenticated user.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Get usage statistics",
        description="Returns current usage stats including posts and reminders count with limits",
        responses={
            200: UsageStatsSerializer,
            404: OpenApiResponse(description="Subscription not found"),
        },
        tags=['Subscriptions']
    )
    def get(self, request):
        """Get usage statistics for current user."""
        try:
            subscription = request.user.subscription
            serializer = UsageStatsSerializer(subscription)
            logger.info(
                f"User {request.user.id} fetched usage stats",
                extra={'user_id': request.user.id}
            )
            return Response(serializer.data, status=status.HTTP_200_OK)

        except UserSubscription.DoesNotExist:
            logger.error(
                f"User {request.user.id} has no subscription",
                extra={'user_id': request.user.id}
            )
            return Response(
                {
                    'error': 'Subscription not found',
                    'code': 'SUBSCRIPTION_NOT_FOUND'
                },
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(
                f"Error fetching usage stats: {str(e)}",
                exc_info=True,
                extra={'user_id': request.user.id}
            )
            return Response(
                {
                    'error': 'Failed to fetch usage statistics',
                    'code': 'USAGE_STATS_ERROR'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ExcessDataView(APIView):
    """
    GET /api/subscriptions/excess-data/

    Get information about excess data after subscription downgrade.
    Returns counts of posts/reminders that exceed FREE tier limits.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get excess data counts for FREE tier users"""
        try:
            from posts.models import SavedPost
            from reminders.models import Reminder

            user = request.user
            subscription = user.subscription

            # Count total active posts (not deleted)
            total_posts = SavedPost.objects.filter(
                user=user,
                is_deleted=False
            ).count()

            # Count reminders
            total_reminders = Reminder.objects.filter(user=user).count()
            active_reminders = Reminder.objects.filter(
                user=user,
                is_active=True
            ).count()
            inactive_reminders = total_reminders - active_reminders

            # Calculate excess
            posts_excess = max(0, total_posts - subscription.posts_limit) if subscription.posts_limit > 0 else 0
            reminders_excess = max(0, total_reminders - subscription.reminders_limit) if subscription.reminders_limit > 0 else 0

            data = {
                "posts": {
                    "total": total_posts,
                    "limit": subscription.posts_limit,
                    "excess": posts_excess,
                    "can_import": subscription.can_import_more_posts(),
                    "visible": min(total_posts, subscription.posts_limit) if subscription.tier == 'FREE' else total_posts
                },
                "reminders": {
                    "total": total_reminders,
                    "active": active_reminders,
                    "inactive": inactive_reminders,
                    "limit": subscription.reminders_limit,
                    "excess": reminders_excess,
                    "can_create": subscription.can_create_reminder()
                }
            }

            return Response(data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(
                f"Error fetching excess data: {str(e)}",
                exc_info=True,
                extra={'user_id': request.user.id}
            )
            return Response(
                {
                    'error': 'Failed to fetch excess data',
                    'code': 'EXCESS_DATA_ERROR'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SubscriptionDetailView(APIView):
    """
    GET /api/subscriptions/me/

    Get detailed subscription information for the authenticated user.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Get subscription details",
        description="Returns detailed subscription information including tier, limits, and billing details",
        responses={
            200: UserSubscriptionSerializer,
            404: OpenApiResponse(description="Subscription not found"),
        },
        tags=['Subscriptions']
    )
    def get(self, request):
        """Get subscription details for current user."""
        try:
            subscription = request.user.subscription
            serializer = UserSubscriptionSerializer(subscription)
            logger.info(
                f"User {request.user.id} fetched subscription details",
                extra={'user_id': request.user.id}
            )
            return Response(serializer.data, status=status.HTTP_200_OK)

        except UserSubscription.DoesNotExist:
            logger.error(
                f"User {request.user.id} has no subscription",
                extra={'user_id': request.user.id}
            )
            return Response(
                {
                    'error': 'Subscription not found',
                    'code': 'SUBSCRIPTION_NOT_FOUND'
                },
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(
                f"Error fetching subscription: {str(e)}",
                exc_info=True,
                extra={'user_id': request.user.id}
            )
            return Response(
                {
                    'error': 'Failed to fetch subscription details',
                    'code': 'SUBSCRIPTION_ERROR'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


# DodoPayments Integration Views
class CreateCheckoutSessionView(APIView):
    """
    POST /api/subscriptions/create-checkout/

    Create a DodoPayments checkout session for upgrading to Premium.

    Requires:
    - User authentication
    - Verified email address
    """

    permission_classes = [IsAuthenticated, IsEmailVerified]

    @extend_schema(
        summary="Create checkout session",
        description="Creates a DodoPayments checkout session for Premium upgrade",
        request=CreateCheckoutRequestSerializer,
        responses={
            200: CreateCheckoutResponseSerializer,
            400: OpenApiResponse(description="Bad request - already Premium or invalid data"),
            500: OpenApiResponse(description="Server error - payment system failure"),
        },
        tags=['Subscriptions']
    )
    def post(self, request):
        """Create DodoPayments checkout session for Premium upgrade."""
        try:
            # Validate user doesn't already have Premium
            if request.user.subscription.tier == 'PREMIUM':
                logger.warning(
                    f"User {request.user.id} attempted checkout but is already Premium",
                    extra={'user_id': request.user.id}
                )
                return Response(
                    {
                        'error': 'User already has Premium subscription',
                        'code': 'ALREADY_PREMIUM'
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Validate request data
            serializer = CreateCheckoutRequestSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    {
                        'error': 'Invalid request data',
                        'code': 'INVALID_REQUEST',
                        'details': serializer.errors
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Get DodoPayments client
            from .dodo_client import get_dodo_client
            dodo_client = get_dodo_client()

            # Create checkout session
            checkout_url = dodo_client.create_checkout_session(
                user=request.user,
                product_id=settings.DODO_PREMIUM_PLAN_ID,
                success_url=serializer.validated_data.get('success_url'),
                cancel_url=serializer.validated_data.get('cancel_url'),
            )

            logger.info(
                f"Created checkout session for user {request.user.id}",
                extra={'user_id': request.user.id}
            )

            return Response(
                {
                    'checkout_url': checkout_url,
                    'message': 'Checkout session created successfully'
                },
                status=status.HTTP_200_OK
            )

        except ValueError as e:
            # Configuration error (missing API keys, plan ID, etc.)
            logger.error(
                f"Configuration error creating checkout session: {str(e)}",
                exc_info=True,
                extra={'user_id': request.user.id}
            )
            return Response(
                {
                    'error': 'Payment system configuration error',
                    'code': 'CONFIGURATION_ERROR'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        except Exception as e:
            # Unexpected error (DodoPayments API failure, etc.)
            logger.error(
                f"Error creating checkout session: {str(e)}",
                exc_info=True,
                extra={'user_id': request.user.id}
            )
            return Response(
                {
                    'error': 'Failed to create checkout session',
                    'code': 'CHECKOUT_ERROR'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


@method_decorator(csrf_exempt, name='dispatch')
class WebhookView(APIView):
    """
    POST /api/subscriptions/webhook/

    Handle DodoPayments webhook events.
    Webhook signature verification and async processing via Celery.
    """

    permission_classes = []  # Webhooks don't use authentication (verified by signature)

    @extend_schema(
        summary="DodoPayments webhook",
        description="Handles DodoPayments webhook events for subscription lifecycle",
        responses={
            200: OpenApiResponse(description="Webhook received and queued for processing"),
            400: OpenApiResponse(description="Invalid signature or malformed payload"),
            500: OpenApiResponse(description="Webhook processing error"),
        },
        tags=['Subscriptions']
    )
    def post(self, request):
        """
        Handle DodoPayments webhook event.

        Flow:
        1. Verify webhook signature (reject if invalid)
        2. Check for duplicate webhook (idempotency)
        3. Store webhook event in database
        4. Queue async processing via Celery task
        5. Return 200 OK immediately
        """
        try:
            # Verify webhook signature using HMAC SHA256
            from .utils import verify_dodo_webhook, parse_webhook_event

            if not verify_dodo_webhook(request):
                logger.warning(
                    "Webhook signature verification failed",
                    extra={
                        'webhook_id': request.headers.get('webhook-id'),
                        'ip_address': request.META.get('REMOTE_ADDR')
                    }
                )
                return Response(
                    {'error': 'Invalid webhook signature'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Parse webhook event data
            event = parse_webhook_event(request)
            webhook_id = event['id']
            event_type = event['type']
            event_data = event['data']

            # Check for duplicate webhook (idempotency)
            if WebhookEvent.objects.filter(webhook_id=webhook_id).exists():
                logger.info(
                    f"Duplicate webhook {webhook_id} received - already processed",
                    extra={'webhook_id': webhook_id, 'event_type': event_type}
                )
                return Response(
                    {'status': 'duplicate', 'message': 'Webhook already processed'},
                    status=status.HTTP_200_OK
                )

            # Create webhook event record for tracking
            webhook_event = WebhookEvent.objects.create(
                webhook_id=webhook_id,
                event_type=event_type,
                payload=event_data,
                processed=False
            )

            # Queue webhook processing via Celery task AFTER database commit
            # This prevents race condition where Celery worker tries to fetch
            # the webhook event before it's committed to the database
            from .tasks import process_webhook_event
            transaction.on_commit(
                lambda: process_webhook_event.delay(webhook_id, event_type, event_data)
            )

            logger.info(
                f"Webhook {webhook_id} received and queued for processing",
                extra={'webhook_id': webhook_id, 'event_type': event_type}
            )

            # Return 200 OK immediately (DodoPayments expects fast response)
            return Response(
                {'status': 'success', 'message': 'Webhook received and queued'},
                status=status.HTTP_200_OK
            )

        except ValueError as e:
            # Invalid JSON or missing headers
            logger.error(
                f"Webhook parsing error: {str(e)}",
                exc_info=True,
                extra={'webhook_id': request.headers.get('webhook-id')}
            )
            return Response(
                {'error': 'Invalid webhook payload'},
                status=status.HTTP_400_BAD_REQUEST
            )

        except Exception as e:
            # Unexpected error
            logger.error(
                f"Webhook processing error: {str(e)}",
                exc_info=True,
                extra={'webhook_id': request.headers.get('webhook-id')}
            )
            return Response(
                {'error': 'Webhook processing failed'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CancelSubscriptionView(APIView):
    """
    POST /api/subscriptions/cancel/

    Cancel the user's active Premium subscription.
    Subscription will remain active until the current billing period ends.

    Requires:
    - User authentication
    - Verified email address
    """

    permission_classes = [IsAuthenticated, IsEmailVerified]

    @extend_schema(
        summary="Cancel subscription",
        description="Cancels the user's Premium subscription at period end",
        responses={
            200: OpenApiResponse(description="Subscription canceled successfully"),
            400: OpenApiResponse(description="No active Premium subscription to cancel"),
            500: OpenApiResponse(description="Cancellation failed"),
        },
        tags=['Subscriptions']
    )
    def post(self, request):
        """Cancel user's Premium subscription."""
        try:
            subscription = request.user.subscription

            # Validate user has active Premium subscription
            if subscription.tier != 'PREMIUM':
                logger.warning(
                    f"User {request.user.id} attempted to cancel but is not Premium",
                    extra={'user_id': request.user.id, 'tier': subscription.tier}
                )
                return Response(
                    {
                        'error': 'No active Premium subscription to cancel',
                        'code': 'NOT_PREMIUM'
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            if not subscription.dodo_subscription_id:
                logger.error(
                    f"User {request.user.id} has Premium tier but no subscription ID",
                    extra={'user_id': request.user.id}
                )
                return Response(
                    {
                        'error': 'No payment subscription found',
                        'code': 'NO_SUBSCRIPTION_ID'
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Cancel subscription via DodoPayments
            from .dodo_client import get_dodo_client
            dodo_client = get_dodo_client()

            dodo_client.cancel_subscription(subscription.dodo_subscription_id)

            # Mark subscription for cancellation at period end
            subscription.cancel_at_period_end = True
            subscription.subscription_status = 'CANCELLED'
            subscription.save(update_fields=[
                'cancel_at_period_end',
                'subscription_status',
                'updated_at'
            ])

            logger.info(
                f"User {request.user.id} canceled subscription",
                extra={
                    'user_id': request.user.id,
                    'dodo_subscription_id': subscription.dodo_subscription_id,
                    'current_period_end': subscription.current_period_end
                }
            )

            return Response(
                {
                    'message': 'Subscription will be canceled at period end',
                    'current_period_end': subscription.current_period_end,
                    'tier': subscription.tier
                },
                status=status.HTTP_200_OK
            )

        except Exception as e:
            logger.error(
                f"Error canceling subscription: {str(e)}",
                exc_info=True,
                extra={'user_id': request.user.id}
            )
            return Response(
                {
                    'error': 'Failed to cancel subscription',
                    'code': 'CANCELLATION_ERROR'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class BillingPortalView(APIView):
    """
    GET /api/subscriptions/billing-portal/

    Get DodoPayments billing portal URL for managing subscription.
    Users can view invoices, update payment methods, and manage subscription.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Get billing portal URL",
        description="Returns DodoPayments billing portal URL for subscription management",
        responses={
            200: BillingPortalResponseSerializer,
            400: OpenApiResponse(description="No billing account found"),
            500: OpenApiResponse(description="Portal generation failed"),
        },
        tags=['Subscriptions']
    )
    def get(self, request):
        """Get DodoPayments billing portal URL."""
        try:
            subscription = request.user.subscription

            # Check if user has DodoPayments customer ID
            if not subscription.dodo_customer_id:
                logger.warning(
                    f"User {request.user.id} has no Dodo customer ID",
                    extra={'user_id': request.user.id}
                )
                return Response(
                    {
                        'error': 'No billing account found. Please upgrade to Premium first.',
                        'code': 'NO_CUSTOMER_ID'
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Get billing portal URL from DodoPayments
            from .dodo_client import get_dodo_client
            dodo_client = get_dodo_client()

            portal_url = dodo_client.get_billing_portal_url(
                customer_id=subscription.dodo_customer_id
            )

            logger.info(
                f"Generated billing portal URL for user {request.user.id}",
                extra={'user_id': request.user.id}
            )

            return Response(
                {
                    'portal_url': portal_url,
                    'message': 'Billing portal URL generated successfully'
                },
                status=status.HTTP_200_OK
            )

        except Exception as e:
            logger.error(
                f"Error generating billing portal URL: {str(e)}",
                exc_info=True,
                extra={'user_id': request.user.id}
            )
            return Response(
                {
                    'error': 'Failed to generate billing portal URL',
                    'code': 'PORTAL_ERROR'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
