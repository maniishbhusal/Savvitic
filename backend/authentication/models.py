from django.contrib.auth.models import AbstractUser
from django.db import models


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