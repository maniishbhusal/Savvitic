from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    reddit_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    reddit_access_token = models.TextField(null=True, blank=True)
    reddit_refresh_token = models.TextField(null=True, blank=True)
    
    def __str__(self):
        return self.username