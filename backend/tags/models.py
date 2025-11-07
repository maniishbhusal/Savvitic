from django.db import models
from django.conf import settings


class Tag(models.Model):
    """
    Tag model for organizing saved posts.
    Users can create custom tags with colors to categorize their saved posts.
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='tags'
    )
    name = models.CharField(max_length=50)
    color = models.CharField(
        max_length=7,
        default='#3B82F6',
        help_text='Hex color code (e.g., #3B82F6)'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        indexes = [
            models.Index(fields=['user', 'name']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'name'],
                name='unique_user_tag_name'
            )
        ]

    def __str__(self):
        return f"{self.user.username} - {self.name}"
