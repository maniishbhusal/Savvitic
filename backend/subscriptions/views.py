"""API views for subscriptions app."""

import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiResponse

from .models import UserSubscription
from .serializers import UserSubscriptionSerializer, UsageStatsSerializer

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


# Placeholder views for DodoPayments integration (Phase 6)
class CreateCheckoutSessionView(APIView):
    """
    POST /api/subscriptions/create-checkout/

    Create a DodoPayments checkout session for upgrading to Premium.
    (To be implemented in Phase 6)
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Create checkout session",
        description="Creates a DodoPayments checkout session (Phase 6)",
        responses={
            501: OpenApiResponse(description="Not implemented yet"),
        },
        tags=['Subscriptions']
    )
    def post(self, request):
        """Create checkout session (placeholder)."""
        return Response(
            {
                'message': 'Checkout session creation will be implemented in Phase 6',
                'code': 'NOT_IMPLEMENTED'
            },
            status=status.HTTP_501_NOT_IMPLEMENTED
        )


class WebhookView(APIView):
    """
    POST /api/subscriptions/webhook/

    Handle DodoPayments webhooks.
    (To be implemented in Phase 6)
    """

    permission_classes = []  # Webhook doesn't require authentication

    @extend_schema(
        summary="DodoPayments webhook",
        description="Handles DodoPayments webhook events (Phase 6)",
        responses={
            501: OpenApiResponse(description="Not implemented yet"),
        },
        tags=['Subscriptions']
    )
    def post(self, request):
        """Handle webhook (placeholder)."""
        return Response(
            {
                'message': 'Webhook handling will be implemented in Phase 6',
                'code': 'NOT_IMPLEMENTED'
            },
            status=status.HTTP_501_NOT_IMPLEMENTED
        )


class CancelSubscriptionView(APIView):
    """
    POST /api/subscriptions/cancel/

    Cancel the current subscription.
    (To be implemented in Phase 6)
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Cancel subscription",
        description="Cancels the current subscription (Phase 6)",
        responses={
            501: OpenApiResponse(description="Not implemented yet"),
        },
        tags=['Subscriptions']
    )
    def post(self, request):
        """Cancel subscription (placeholder)."""
        return Response(
            {
                'message': 'Subscription cancellation will be implemented in Phase 6',
                'code': 'NOT_IMPLEMENTED'
            },
            status=status.HTTP_501_NOT_IMPLEMENTED
        )


class BillingPortalView(APIView):
    """
    GET /api/subscriptions/billing-portal/

    Get the DodoPayments billing portal URL.
    (To be implemented in Phase 6)
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Get billing portal URL",
        description="Returns DodoPayments billing portal URL (Phase 6)",
        responses={
            501: OpenApiResponse(description="Not implemented yet"),
        },
        tags=['Subscriptions']
    )
    def get(self, request):
        """Get billing portal URL (placeholder)."""
        return Response(
            {
                'message': 'Billing portal will be implemented in Phase 6',
                'code': 'NOT_IMPLEMENTED'
            },
            status=status.HTTP_501_NOT_IMPLEMENTED
        )
