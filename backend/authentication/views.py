import os
import secrets
import requests
from django.conf import settings
from django.shortcuts import redirect
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model

User = get_user_model()

REDDIT_AUTH_URL = "https://www.reddit.com/api/v1/authorize"
REDDIT_TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
REDDIT_USER_URL = "https://oauth.reddit.com/api/v1/me"

class RedditLoginView(APIView):
    """Initiates Reddit OAuth flow"""
    
    def get(self, request):
        # Generate a random state for CSRF protection
        state = secrets.token_urlsafe(32)
        
        # Store state in session (you'll need to enable sessions)
        request.session['oauth_state'] = state
        
        # Build Reddit authorization URL
        params = {
            'client_id': os.getenv('REDDIT_CLIENT_ID'),
            'response_type': 'code',
            'state': state,
            'redirect_uri': os.getenv('REDDIT_REDIRECT_URI'),
            'duration': 'permanent',
            'scope': 'identity history read save'
        }
        
        auth_url = f"{REDDIT_AUTH_URL}?{'&'.join([f'{k}={v}' for k, v in params.items()])}"
        
        return Response({
            'auth_url': auth_url
        })


class RedditCallbackView(APIView):
    """Handles Reddit OAuth callback"""
    
    def get(self, request):
        # Get authorization code and state from query params
        code = request.GET.get('code')
        state = request.GET.get('state')
        error = request.GET.get('error')
        
        if error:
            frontend_url = os.getenv('FRONTEND_URL')
            return redirect(f"{frontend_url}/?error={error}")
        
        # Verify state (CSRF protection)
        stored_state = request.session.get('oauth_state')
        if not state or state != stored_state:
            frontend_url = os.getenv('FRONTEND_URL')
            return redirect(f"{frontend_url}/?error=invalid_state")
        
        # Exchange code for access token
        auth = (
            os.getenv('REDDIT_CLIENT_ID'),
            os.getenv('REDDIT_CLIENT_SECRET')
        )
        
        data = {
            'grant_type': 'authorization_code',
            'code': code,
            'redirect_uri': os.getenv('REDDIT_REDIRECT_URI')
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
                headers=headers
            )
            token_response.raise_for_status()
            token_data = token_response.json()
            
            access_token = token_data.get('access_token')
            refresh_token = token_data.get('refresh_token')
            
            # Get user info from Reddit
            user_headers = {
                'Authorization': f'Bearer {access_token}',
                'User-Agent': 'Savvitic/1.0'
            }
            
            user_response = requests.get(
                REDDIT_USER_URL,
                headers=user_headers
            )
            user_response.raise_for_status()
            user_data = user_response.json()
            
            # Create or update user in database
            reddit_username = user_data.get('name')
            reddit_id = user_data.get('id')
            
            user, created = User.objects.get_or_create(
                username=reddit_username,
                defaults={
                    'email': f'{reddit_username}@reddit.placeholder.com'
                }
            )
            
            # Store Reddit tokens (you'll need to add these fields to your User model)
            user.reddit_access_token = access_token
            user.reddit_refresh_token = refresh_token
            user.reddit_id = reddit_id
            user.save()
            
            # Generate JWT tokens for your app
            refresh = RefreshToken.for_user(user)
            jwt_access_token = str(refresh.access_token)
            jwt_refresh_token = str(refresh)
            
            # Redirect to frontend with tokens
            frontend_url = os.getenv('FRONTEND_URL')
            return redirect(
                f"{frontend_url}/auth/callback?access_token={jwt_access_token}&refresh_token={jwt_refresh_token}"
            )
            
        except requests.exceptions.RequestException as e:
            frontend_url = os.getenv('FRONTEND_URL')
            return redirect(f"{frontend_url}/?error=authentication_failed")


class UserProfileView(APIView):
    """Get authenticated user's profile"""
    
    def get(self, request):
        if not request.user.is_authenticated:
            return Response(
                {'error': 'Not authenticated'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        return Response({
            'username': request.user.username,
            'reddit_id': getattr(request.user, 'reddit_id', None),
            'email': request.user.email
        })