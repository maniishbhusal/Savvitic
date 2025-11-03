from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from datetime import timedelta
import secrets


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