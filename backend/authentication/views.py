import os
import logging
import requests
from datetime import timedelta
from django.conf import settings
from django.shortcuts import redirect
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView as BaseTokenRefreshView
from django.contrib.auth import get_user_model
from .serializers import UserSerializer
from .models import OAuthState

logger = logging.getLogger(__name__)
User = get_user_model()

REDDIT_AUTH_URL = "https://www.reddit.com/api/v1/authorize"
REDDIT_TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
REDDIT_USER_URL = "https://oauth.reddit.com/api/v1/me"


class RedditLoginView(APIView):
    """Initiates Reddit OAuth flow"""
    permission_classes = [AllowAny]
    
    def get(self, request):
        # Clean up expired states
        OAuthState.cleanup_expired()
        
        # Create and store state in database
        oauth_state = OAuthState.create_state()
        state = oauth_state.state
        
        # Build Reddit authorization URL
        params = {
            'client_id': settings.REDDIT_CLIENT_ID,
            'response_type': 'code',
            'state': state,
            'redirect_uri': settings.REDDIT_REDIRECT_URI,
            'duration': 'permanent',
            'scope': 'identity history read save'
        }
        
        param_string = '&'.join([f'{k}={v}' for k, v in params.items()])
        auth_url = f"{REDDIT_AUTH_URL}?{param_string}"
        
        return Response({
            'auth_url': auth_url,
            'state': state
        })


class RedditCallbackView(APIView):
    """Handles Reddit OAuth callback"""
    permission_classes = [AllowAny]
    
    def get(self, request):
        # Get authorization code and state from query params
        code = request.GET.get('code')
        state = request.GET.get('state')
        error = request.GET.get('error')
        
        frontend_url = settings.FRONTEND_URL
        
        if error:
            return redirect(f"{frontend_url}/?error={error}")
        
        if not code or not state:
            return redirect(f"{frontend_url}/?error=missing_parameters")
        
        # Verify state using database
        if not OAuthState.validate_state(state):
            return redirect(f"{frontend_url}/?error=invalid_state")
        
        # Exchange code for access token
        auth = (
            settings.REDDIT_CLIENT_ID,
            settings.REDDIT_CLIENT_SECRET
        )
        
        data = {
            'grant_type': 'authorization_code',
            'code': code,
            'redirect_uri': settings.REDDIT_REDIRECT_URI
        }
        
        headers = {
            'User-Agent': 'Savvitic/1.0'
        }
        
        try:
            # Get access token
            token_response = requests.post(
                REDDIT_TOKEN_URL,
                auth=auth,
                data=data,
                headers=headers,
                timeout=10
            )
            token_response.raise_for_status()
            token_data = token_response.json()
            
            access_token = token_data.get('access_token')
            refresh_token = token_data.get('refresh_token')
            expires_in = token_data.get('expires_in', 3600)
            
            if not access_token:
                return redirect(f"{frontend_url}/?error=no_access_token")
            
            # Calculate token expiration
            token_expires_at = timezone.now() + timedelta(seconds=expires_in)
            
            # Get user info from Reddit
            user_headers = {
                'Authorization': f'Bearer {access_token}',
                'User-Agent': 'Savvitic/1.0'
            }
            
            user_response = requests.get(
                REDDIT_USER_URL,
                headers=user_headers,
                timeout=10
            )
            user_response.raise_for_status()
            user_data = user_response.json()
            
            # Create or update user in database
            reddit_username = user_data.get('name')
            reddit_id = user_data.get('id')
            
            if not reddit_username or not reddit_id:
                return redirect(f"{frontend_url}/?error=invalid_user_data")
            
            # Create or update user
            # For new users: empty email (will be collected after OAuth)
            # For existing users: preserve their existing data
            user, created = User.objects.update_or_create(
                reddit_id=reddit_id,
                defaults={
                    'username': reddit_username,
                    'reddit_access_token': access_token,
                    'reddit_refresh_token': refresh_token,
                    'reddit_token_expires_at': token_expires_at,
                }
            )

            # If this is a new user, set empty email to trigger email collection
            if created:
                user.email = ''
                user.email_collection_completed = False
                user.save(update_fields=['email', 'email_collection_completed'])

            # Generate JWT tokens for your app
            refresh = RefreshToken.for_user(user)
            jwt_access_token = str(refresh.access_token)
            jwt_refresh_token = str(refresh)

            # Calculate JWT token expiration time (timestamp in seconds)
            access_token_expires_at = int((timezone.now() + settings.SIMPLE_JWT['ACCESS_TOKEN_LIFETIME']).timestamp())

            # Determine redirect URL based on email collection status
            # New users or users without email -> email collection page
            # Existing users with email -> dashboard
            if not user.email_collection_completed or not user.email:
                redirect_path = "/email-collection"
                logger.info(f"New user {user.id} created, redirecting to email collection")
            else:
                redirect_path = "/auth/callback"
                logger.info(f"Existing user {user.id} logged in, redirecting to dashboard")

            # Redirect to frontend with tokens and expiration time
            return redirect(
                f"{frontend_url}{redirect_path}?access_token={jwt_access_token}&refresh_token={jwt_refresh_token}&expires_at={access_token_expires_at}"
            )
            
        except requests.exceptions.RequestException as e:
            logger.error(
                f"Reddit OAuth error: {str(e)}",
                exc_info=True,
                extra={'state': state[:10] if state else None}
            )
            return redirect(f"{frontend_url}/?error=authentication_failed")
        except Exception as e:
            logger.error(
                f"Unexpected error during Reddit OAuth: {str(e)}",
                exc_info=True,
                extra={'state': state[:10] if state else None}
            )
            return redirect(f"{frontend_url}/?error=server_error")


class UserProfileView(APIView):
    """Get authenticated user's profile"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

    def patch(self, request):
        from authentication.tasks import send_verification_email_task

        user = request.user
        old_email = user.email

        serializer = UserSerializer(
            user,
            data=request.data,
            partial=True
        )
        if serializer.is_valid():
            user = serializer.save()

            # Check if email was changed
            new_email = user.email
            if 'email' in request.data and new_email != old_email:
                if new_email:
                    # Email was added or changed - require re-verification
                    user.email_verified = False
                    user.email_notifications_enabled = False  # Disable until verified
                    user.save(update_fields=['email_verified', 'email_notifications_enabled'])

                    # Generate token and send verification email
                    user.generate_verification_token()
                    send_verification_email_task.delay(user.id)

                    logger.info(
                        f"Email changed for user {user.id}, verification email sent",
                        extra={'user_id': user.id, 'new_email': new_email}
                    )

            return Response(serializer.data)
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


class LogoutView(APIView):
    """Logout user and blacklist refresh token"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data.get('refresh_token')
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
                logger.info(f"User {request.user.id} logged out successfully")

            return Response(
                {'message': 'Successfully logged out'},
                status=status.HTTP_205_RESET_CONTENT
            )
        except Exception as e:
            logger.error(
                f"Logout failed for user {request.user.id}: {str(e)}",
                exc_info=True,
                extra={'user_id': request.user.id}
            )
            return Response(
                {'error': 'Failed to logout', 'code': 'LOGOUT_FAILED'},
                status=status.HTTP_400_BAD_REQUEST
            )


class RefreshRedditTokenView(APIView):
    """Refresh Reddit access token"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user

        if not user.has_reddit_auth:
            return Response(
                {'error': 'No Reddit authentication found', 'code': 'NO_REDDIT_AUTH'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            token_data = user.refresh_reddit_token()
            logger.info(f"Reddit token refreshed successfully for user {user.id}")
            return Response({
                'message': 'Reddit token refreshed successfully',
                'expires_at': token_data['expires_at'],
                'expires_in': token_data['expires_in']
            })
        except ValueError as e:
            logger.warning(
                f"Reddit token refresh failed for user {user.id}: {str(e)}",
                extra={'user_id': user.id}
            )
            return Response(
                {'error': str(e), 'code': 'REDDIT_REFRESH_FAILED'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(
                f"Unexpected error refreshing Reddit token for user {user.id}: {str(e)}",
                exc_info=True,
                extra={'user_id': user.id}
            )
            return Response(
                {'error': 'Failed to refresh Reddit token', 'code': 'REDDIT_REFRESH_ERROR'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class RedditTokenStatusView(APIView):
    """Check Reddit token status and auto-refresh if needed"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        if not user.has_reddit_auth:
            return Response({
                'authenticated': False,
                'message': 'No Reddit authentication found'
            })

        # Auto-refresh if token needs refresh
        if user.needs_reddit_token_refresh:
            try:
                user.refresh_reddit_token()
                return Response({
                    'authenticated': True,
                    'token_refreshed': True,
                    'expires_at': user.reddit_token_expires_at,
                    'message': 'Token automatically refreshed'
                })
            except Exception as e:
                return Response({
                    'authenticated': False,
                    'error': 'Failed to refresh token',
                    'message': str(e)
                }, status=status.HTTP_400_BAD_REQUEST)

        return Response({
            'authenticated': True,
            'token_refreshed': False,
            'expires_at': user.reddit_token_expires_at,
            'is_expired': user.is_reddit_token_expired
        })


class CustomTokenRefreshView(BaseTokenRefreshView):
    """
    Custom JWT token refresh view that includes expiration time in response
    """
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)

        # If refresh was successful, add expiration time
        if response.status_code == 200:
            # Calculate expiration time for the new access token
            access_token_expires_at = int(
                (timezone.now() + settings.SIMPLE_JWT['ACCESS_TOKEN_LIFETIME']).timestamp()
            )
            response.data['expires_at'] = access_token_expires_at

        return response


class CompleteEmailSetupView(APIView):
    """Complete email setup during onboarding (after Reddit OAuth)"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from authentication.tasks import send_verification_email_task

        user = request.user
        email = request.data.get('email')
        enable_notifications = request.data.get('email_notifications_enabled', True)

        # Validate email is provided
        if not email:
            return Response(
                {
                    'error': 'Email is required',
                    'code': 'EMAIL_REQUIRED'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate email format
        from django.core.validators import validate_email
        from django.core.exceptions import ValidationError

        try:
            validate_email(email)
        except ValidationError:
            return Response(
                {
                    'error': 'Invalid email format',
                    'code': 'INVALID_EMAIL'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check if email is already taken by another user
        if User.objects.filter(email=email).exclude(id=user.id).exists():
            return Response(
                {
                    'error': 'This email is already in use',
                    'code': 'EMAIL_IN_USE'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Update user email and settings
        user.email = email
        user.email_collection_completed = True
        user.email_verified = False  # Needs verification
        user.email_notifications_enabled = enable_notifications
        user.save(update_fields=[
            'email',
            'email_collection_completed',
            'email_verified',
            'email_notifications_enabled'
        ])

        # Generate verification token and send email
        user.generate_verification_token()
        send_verification_email_task.delay(user.id)

        logger.info(
            f"Email setup completed for user {user.id}, verification email sent",
            extra={'user_id': user.id, 'email': email}
        )

        return Response({
            'message': 'Email setup completed. Please check your inbox for verification link.',
            'email': email,
            'email_notifications_enabled': enable_notifications,
            'expires_in_hours': settings.EMAIL_VERIFICATION_EXPIRY_HOURS
        })


class SendVerificationEmailView(APIView):
    """Send or resend email verification email"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from authentication.tasks import send_verification_email_task
        from django.core.cache import cache

        user = request.user

        # Check if user has email
        if not user.email:
            return Response(
                {
                    'error': 'No email set. Please add an email first.',
                    'code': 'NO_EMAIL'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check if email is already verified
        if user.email_verified:
            return Response(
                {
                    'message': 'Email is already verified',
                    'code': 'ALREADY_VERIFIED'
                },
                status=status.HTTP_200_OK
            )

        # Rate limiting: 3 emails per hour per user
        cache_key = f'email_verification_limit_{user.id}'
        send_count = cache.get(cache_key, 0)

        if send_count >= 3:
            return Response(
                {
                    'error': 'Too many verification emails sent. Please try again later.',
                    'code': 'RATE_LIMIT_EXCEEDED'
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )

        try:
            # Generate new verification token
            token = user.generate_verification_token()

            # Send verification email via Celery
            send_verification_email_task.delay(user.id)

            # Increment rate limit counter (1 hour expiry)
            cache.set(cache_key, send_count + 1, 3600)

            logger.info(
                f"Verification email triggered for user {user.id}",
                extra={'user_id': user.id, 'email': user.email}
            )

            return Response({
                'message': 'Verification email sent successfully. Please check your inbox.',
                'email': user.email,
                'expires_in_hours': settings.EMAIL_VERIFICATION_EXPIRY_HOURS
            })

        except Exception as e:
            logger.error(
                f"Failed to send verification email for user {user.id}: {str(e)}",
                exc_info=True,
                extra={'user_id': user.id}
            )
            return Response(
                {
                    'error': 'Failed to send verification email. Please try again.',
                    'code': 'EMAIL_SEND_FAILED'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class VerifyEmailView(APIView):
    """Verify email using token from email link"""
    permission_classes = []  # Public endpoint
    authentication_classes = []  # No authentication required

    def get(self, request, token):
        from authentication.models import User

        try:
            # Find user by verification token
            user = User.objects.get(
                email_verification_token=token,
                email_verified=False
            )

            # Check if token is expired
            if user.is_email_verification_expired:
                logger.warning(
                    f"Expired verification token used for user {user.id}",
                    extra={'user_id': user.id}
                )
                # Redirect to frontend error page
                frontend_url = settings.FRONTEND_URL.rstrip('/')
                return redirect(f"{frontend_url}/verify-email-error?reason=expired")

            # Mark email as verified, clear token, and auto-enable email notifications
            user.email_verified = True
            user.email_verification_token = None
            user.email_verification_sent_at = None
            user.email_notifications_enabled = True  # Auto-enable after verification
            user.save(update_fields=[
                'email_verified',
                'email_verification_token',
                'email_verification_sent_at',
                'email_notifications_enabled'
            ])

            logger.info(
                f"Email verified successfully for user {user.id}, notifications auto-enabled",
                extra={'user_id': user.id, 'email': user.email}
            )

            # Redirect to frontend success page
            frontend_url = settings.FRONTEND_URL.rstrip('/')
            return redirect(f"{frontend_url}/verify-email-success")

        except User.DoesNotExist:
            logger.warning(
                f"Invalid or already used verification token: {token[:10]}..."
            )
            # Redirect to frontend error page
            frontend_url = settings.FRONTEND_URL.rstrip('/')
            return redirect(f"{frontend_url}/verify-email-error?reason=invalid")

        except Exception as e:
            logger.error(
                f"Error during email verification: {str(e)}",
                exc_info=True
            )
            frontend_url = settings.FRONTEND_URL.rstrip('/')
            return redirect(f"{frontend_url}/verify-email-error?reason=error")