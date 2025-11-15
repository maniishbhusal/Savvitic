"""
Utility functions for DodoPayments integration.

Includes webhook signature verification and helper methods.
"""

import hmac
import hashlib
import logging
from typing import Dict, Any
from django.conf import settings
from django.http import HttpRequest

logger = logging.getLogger(__name__)


def verify_dodo_webhook(request: HttpRequest) -> bool:
    """
    Verify the signature of a DodoPayments webhook request.

    DodoPayments uses HMAC SHA256 to sign webhooks following the
    Standard Webhooks specification. The signature is computed by
    concatenating webhook-id, webhook-timestamp, and the raw payload
    (separated by periods), then signing with the webhook secret.

    In development with ngrok, signature verification can be bypassed by setting
    BYPASS_WEBHOOK_VERIFICATION=True in development.py. This is necessary because
    ngrok modifies requests in ways that break signature verification.

    SECURITY: NEVER set BYPASS_WEBHOOK_VERIFICATION=True in production!

    Args:
        request: Django HttpRequest object containing webhook headers and body

    Returns:
        bool: True if signature is valid, False otherwise

    Raises:
        ValueError: If required headers are missing
    """
    # Development bypass for ngrok
    if getattr(settings, 'BYPASS_WEBHOOK_VERIFICATION', False):
        logger.warning(
            "⚠️  WEBHOOK SIGNATURE VERIFICATION BYPASSED (development mode)",
            extra={'webhook_id': request.headers.get('webhook-id')}
        )
        return True

    # Get required headers
    webhook_id = request.headers.get('webhook-id')
    webhook_timestamp = request.headers.get('webhook-timestamp')
    webhook_signature = request.headers.get('webhook-signature')

    logger.info(
        "Verifying webhook signature",
        extra={
            'webhook_id': webhook_id,
            'has_timestamp': bool(webhook_timestamp),
            'has_signature': bool(webhook_signature),
            'signature_length': len(webhook_signature) if webhook_signature else 0
        }
    )

    if not all([webhook_id, webhook_timestamp, webhook_signature]):
        logger.warning(
            "Webhook missing required headers",
            extra={
                'has_id': bool(webhook_id),
                'has_timestamp': bool(webhook_timestamp),
                'has_signature': bool(webhook_signature),
                'all_headers': dict(request.headers)
            }
        )
        raise ValueError("Missing required webhook headers")

    if not settings.DODO_WEBHOOK_SECRET:
        logger.error("DODO_WEBHOOK_SECRET is not configured")
        raise ValueError("Webhook secret not configured")

    try:
        # Get raw body as bytes
        raw_body = request.body

        # Construct the signed message: webhook-id.webhook-timestamp.payload
        signed_message = f"{webhook_id}.{webhook_timestamp}.{raw_body.decode('utf-8')}"

        logger.debug(
            "Constructing signature",
            extra={
                'webhook_id': webhook_id,
                'timestamp': webhook_timestamp,
                'body_length': len(raw_body),
                'signed_message_length': len(signed_message)
            }
        )

        # Compute HMAC SHA256 signature
        expected_signature = hmac.new(
            settings.DODO_WEBHOOK_SECRET.encode('utf-8'),
            signed_message.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        # Extract the signature from the header (format: "v1,signature")
        # DodoPayments may prefix with version like "v1,"
        signature_value = webhook_signature
        if ',' in webhook_signature:
            # Handle versioned signature format: "v1,abc123..."
            signature_value = webhook_signature.split(',', 1)[1]

        logger.debug(
            "Comparing signatures",
            extra={
                'webhook_id': webhook_id,
                'expected_sig_prefix': expected_signature[:20],
                'received_sig_prefix': signature_value[:20],
                'expected_length': len(expected_signature),
                'received_length': len(signature_value)
            }
        )

        # Compare signatures using constant-time comparison
        is_valid = hmac.compare_digest(expected_signature, signature_value)

        if is_valid:
            logger.info(
                "✓ Webhook signature verified successfully",
                extra={'webhook_id': webhook_id}
            )
        else:
            logger.warning(
                "✗ Webhook signature verification failed",
                extra={
                    'webhook_id': webhook_id,
                    'expected_prefix': expected_signature[:10],
                    'received_prefix': signature_value[:10]
                }
            )

        return is_valid

    except Exception as e:
        logger.error(
            f"Error verifying webhook signature: {str(e)}",
            exc_info=True,
            extra={'webhook_id': webhook_id}
        )
        return False


def parse_webhook_event(request: HttpRequest) -> Dict[str, Any]:
    """
    Parse a DodoPayments webhook event from the request.

    Args:
        request: Django HttpRequest object containing webhook data

    Returns:
        Dict containing parsed event data with 'type' and 'data' fields

    Raises:
        ValueError: If request body is invalid JSON
    """
    import json

    try:
        event_data = json.loads(request.body)

        # Extract event type and data
        event = {
            'type': event_data.get('type'),
            'data': event_data.get('data', {}),
            'id': request.headers.get('webhook-id'),
            'timestamp': request.headers.get('webhook-timestamp'),
        }

        logger.info(
            f"Parsed webhook event: {event['type']}",
            extra={'event_id': event['id'], 'event_type': event['type']}
        )

        return event

    except json.JSONDecodeError as e:
        logger.error(
            f"Failed to parse webhook JSON: {str(e)}",
            exc_info=True
        )
        raise ValueError("Invalid JSON in webhook body")
