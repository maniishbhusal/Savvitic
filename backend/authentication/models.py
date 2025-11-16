from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from datetime import timedelta
import secrets
import requests


class User(AbstractUser):
    """Custom User model with Reddit OAuth fields"""
    
    reddit_id = models.CharField(
        max_length=100, 
        unique=True, 
        null=True, 
        blank=True,
        db_index=True,
        help_text="Reddit user ID"
    )
    reddit_access_token = models.TextField(
        null=True, 
        blank=True,
        help_text="Reddit OAuth access token"
    )
    reddit_refresh_token = models.TextField(
        null=True, 
        blank=True,
        help_text="Reddit OAuth refresh token"
    )
    reddit_token_expires_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the Reddit access token expires"
    )

    # Email notification and verification fields
    email_notifications_enabled = models.BooleanField(
        default=False,
        help_text="Enable email notifications for reminders"
    )
    email_verified = models.BooleanField(
        default=False,
        help_text="Whether the user email has been verified"
    )
    email_collection_completed = models.BooleanField(
        default=False,
        help_text="Whether user has completed email collection during onboarding"
    )
    email_verification_token = models.CharField(
        max_length=64,
        null=True,
        blank=True,
        unique=True,
        db_index=True,
        help_text="Token for email verification"
    )
    email_verification_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the verification email was last sent"
    )

    # Reddit saved posts sync tracking
    last_import_completed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the last successful import of Reddit saved posts completed"
    )
    last_synced_reddit_post_id = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text="Reddit ID of the most recently synced post (for incremental sync)"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.username
    
    @property
    def has_reddit_auth(self):
        """Check if user has valid Reddit authentication"""
        return bool(self.reddit_access_token and self.reddit_refresh_token)

    @property
    def is_reddit_token_expired(self):
        """Check if Reddit access token is expired"""
        if not self.reddit_token_expires_at:
            return True
        return timezone.now() >= self.reddit_token_expires_at

    @property
    def needs_reddit_token_refresh(self):
        """Check if Reddit token needs refresh (5 minutes before expiry)"""
        if not self.reddit_token_expires_at:
            return True
        # Refresh 5 minutes before expiration
        buffer_time = timedelta(minutes=5)
        return timezone.now() >= (self.reddit_token_expires_at - buffer_time)

    @property
    def is_email_verification_expired(self):
        """Check if email verification token is expired (24 hours)"""
        from django.conf import settings
        if not self.email_verification_sent_at:
            return True
        expiry_hours = getattr(settings, 'EMAIL_VERIFICATION_EXPIRY_HOURS', 24)
        expiry_time = self.email_verification_sent_at + timedelta(hours=expiry_hours)
        return timezone.now() >= expiry_time

    @property
    def is_onboarding_complete(self):
        """Check if user has completed full onboarding (email collected and verified)"""
        return self.email_collection_completed and self.email_verified and bool(self.email)

    def generate_verification_token(self):
        """Generate and save a new email verification token"""
        self.email_verification_token = secrets.token_urlsafe(32)
        self.email_verification_sent_at = timezone.now()
        self.save(update_fields=['email_verification_token', 'email_verification_sent_at'])
        return self.email_verification_token

    def clear_verification_token(self):
        """Clear email verification token after successful verification"""
        self.email_verification_token = None
        self.email_verification_sent_at = None
        self.save(update_fields=['email_verification_token', 'email_verification_sent_at'])

    def refresh_reddit_token(self):
        """Refresh Reddit access token using refresh token"""
        from django.conf import settings

        if not self.reddit_refresh_token:
            raise ValueError("No refresh token available")

        REDDIT_TOKEN_URL = "https://www.reddit.com/api/v1/access_token"

        auth = (
            settings.REDDIT_CLIENT_ID,
            settings.REDDIT_CLIENT_SECRET
        )

        data = {
            'grant_type': 'refresh_token',
            'refresh_token': self.reddit_refresh_token
        }

        headers = {
            'User-Agent': 'Savvitic/1.0'
        }

        try:
            response = requests.post(
                REDDIT_TOKEN_URL,
                auth=auth,
                data=data,
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            token_data = response.json()

            access_token = token_data.get('access_token')
            expires_in = token_data.get('expires_in', 3600)

            if not access_token:
                raise ValueError("No access token in response")

            # Update user's Reddit tokens
            self.reddit_access_token = access_token
            self.reddit_token_expires_at = timezone.now() + timedelta(seconds=expires_in)
            self.save(update_fields=['reddit_access_token', 'reddit_token_expires_at'])

            return {
                'access_token': access_token,
                'expires_in': expires_in,
                'expires_at': self.reddit_token_expires_at
            }

        except requests.exceptions.RequestException as e:
            raise ValueError(f"Failed to refresh Reddit token: {str(e)}")


class OAuthState(models.Model):
    """Store OAuth states for CSRF protection"""
    
    state = models.CharField(max_length=255, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)
    
    class Meta:
        verbose_name = 'OAuth State'
        verbose_name_plural = 'OAuth States'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"State {self.state[:10]}... (used: {self.used})"
    
    @classmethod
    def create_state(cls):
        """Create a new OAuth state"""
        state = secrets.token_urlsafe(32)
        expires_at = timezone.now() + timedelta(minutes=10)
        return cls.objects.create(state=state, expires_at=expires_at)
    
    @classmethod
    def validate_state(cls, state):
        """Validate and mark state as used"""
        try:
            obj = cls.objects.get(
                state=state,
                used=False,
                expires_at__gt=timezone.now()
            )
            obj.used = True
            obj.save()
            return True
        except cls.DoesNotExist:
            return False
    
    @classmethod
    def cleanup_expired(cls):
        """Remove expired states"""
        cls.objects.filter(expires_at__lt=timezone.now()).delete()