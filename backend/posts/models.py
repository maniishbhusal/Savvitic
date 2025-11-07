"""
Models for posts app - Reddit saved posts and import jobs.
"""

from django.db import models
from django.conf import settings
from django.utils import timezone


class SavedPost(models.Model):
    """
    Represents a Reddit post saved by the user.
    Stores post metadata and content for search and organization.
    """

    POST_TYPE_CHOICES = [
        ("text", "Text Post"),
        ("link", "Link Post"),
        ("image", "Image Post"),
        ("video", "Video Post"),
        ("gallery", "Gallery Post"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="saved_posts",
        help_text="User who saved this post",
    )
    reddit_post_id = models.CharField(
        max_length=20,
        unique=True,
        db_index=True,
        help_text="Reddit's unique post ID (e.g., t3_abc123)",
    )
    title = models.TextField(
        help_text="Post title - indexed for full-text search"
    )
    content = models.TextField(
        blank=True,
        default="",
        help_text="Post content/selftext",
    )
    author = models.CharField(
        max_length=100,
        help_text="Reddit username of post author",
    )
    subreddit = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Subreddit where post was made",
    )
    post_type = models.CharField(
        max_length=20,
        choices=POST_TYPE_CHOICES,
        default="text",
        help_text="Type of post content",
    )
    url = models.URLField(
        max_length=500,
        blank=True,
        default="",
        help_text="URL to the post or linked content",
    )
    thumbnail = models.URLField(
        max_length=500,
        blank=True,
        default="",
        help_text="Thumbnail image URL",
    )
    score = models.IntegerField(
        default=0,
        help_text="Reddit score (upvotes - downvotes)",
    )
    num_comments = models.IntegerField(
        default=0,
        help_text="Number of comments on the post",
    )
    reddit_created_at = models.DateTimeField(
        help_text="When the post was created on Reddit",
    )
    saved_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the post was saved to Savvitic",
    )
    last_synced_at = models.DateTimeField(
        auto_now=True,
        help_text="Last time post data was synced from Reddit",
    )
    notes = models.TextField(
        blank=True,
        default="",
        help_text="User's personal notes about this post",
    )
    tags = models.ManyToManyField(
        'tags.Tag',
        related_name='posts',
        blank=True,
        help_text="Tags for organizing this post",
    )
    is_deleted = models.BooleanField(
        default=False,
        help_text="Soft delete flag",
    )
    deleted_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the post was deleted",
    )

    class Meta:
        ordering = ["-saved_at"]
        indexes = [
            models.Index(fields=["user", "-saved_at"]),
            models.Index(fields=["user", "subreddit"]),
            models.Index(fields=["reddit_post_id"]),
            models.Index(fields=["is_deleted"]),
        ]
        verbose_name = "Saved Post"
        verbose_name_plural = "Saved Posts"

    def __str__(self):
        return f"{self.title[:50]} - u/{self.author}"

    def soft_delete(self):
        """Soft delete the post"""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at"])


class ImportJob(models.Model):
    """
    Tracks the status of a Reddit saves import job.
    Provides progress tracking for long-running imports.
    """

    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("IN_PROGRESS", "In Progress"),
        ("COMPLETED", "Completed"),
        ("FAILED", "Failed"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="import_jobs",
        help_text="User who initiated the import",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING",
        help_text="Current status of the import job",
    )
    total_items = models.IntegerField(
        default=0,
        help_text="Total number of posts to import",
    )
    processed_items = models.IntegerField(
        default=0,
        help_text="Number of posts processed so far",
    )
    failed_items = models.IntegerField(
        default=0,
        help_text="Number of posts that failed to import",
    )
    started_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the import started",
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the import completed",
    )
    error_message = models.TextField(
        blank=True,
        default="",
        help_text="Error message if import failed",
    )
    estimated_time_remaining = models.IntegerField(
        null=True,
        blank=True,
        help_text="Estimated seconds remaining",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the import job was created",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Last update time",
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["status"]),
        ]
        verbose_name = "Import Job"
        verbose_name_plural = "Import Jobs"

    def __str__(self):
        return f"Import Job {self.id} - {self.user.username} - {self.status}"

    @property
    def progress_percentage(self):
        """Calculate progress percentage"""
        if self.total_items == 0:
            return 0
        return int((self.processed_items / self.total_items) * 100)

    @property
    def is_complete(self):
        """Check if import is complete"""
        return self.status in ["COMPLETED", "FAILED"]

    def mark_started(self):
        """Mark the job as started"""
        self.status = "IN_PROGRESS"
        self.started_at = timezone.now()
        self.save(update_fields=["status", "started_at"])

    def mark_completed(self):
        """Mark the job as completed"""
        self.status = "COMPLETED"
        self.completed_at = timezone.now()
        self.save(update_fields=["status", "completed_at"])

    def mark_failed(self, error_message):
        """Mark the job as failed with error message"""
        self.status = "FAILED"
        self.completed_at = timezone.now()
        self.error_message = error_message
        self.save(update_fields=["status", "completed_at", "error_message"])

    def update_progress(self, processed_count, estimated_time=None):
        """Update progress information"""
        self.processed_items = processed_count
        update_fields = ["processed_items", "updated_at"]

        if estimated_time is not None:
            self.estimated_time_remaining = estimated_time
            update_fields.append("estimated_time_remaining")

        self.save(update_fields=update_fields)
