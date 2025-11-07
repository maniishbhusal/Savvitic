"""
Tests for tags models.
"""

import pytest
from django.db import IntegrityError
from tags.models import Tag


@pytest.mark.django_db
class TestTagModel:
    """Tests for Tag model"""

    def test_create_tag(self, user):
        """Test creating a tag"""
        tag = Tag.objects.create(
            user=user,
            name="Python",
            color="#3B82F6"
        )
        assert tag.id is not None
        assert tag.name == "Python"
        assert tag.color == "#3B82F6"
        assert tag.user == user
        assert tag.created_at is not None

    def test_tag_string_representation(self, user):
        """Test tag __str__ method"""
        tag = Tag.objects.create(
            user=user,
            name="Django",
            color="#10B981"
        )
        assert str(tag) == f"{user.username} - Django"

    def test_tag_default_color(self, user):
        """Test tag default color"""
        tag = Tag.objects.create(
            user=user,
            name="JavaScript"
        )
        assert tag.color == "#3B82F6"  # Default blue color

    def test_unique_constraint_user_and_name(self, user):
        """Test unique constraint on user + name"""
        # Create first tag
        Tag.objects.create(
            user=user,
            name="Python",
            color="#3B82F6"
        )

        # Try to create duplicate tag (same user + name)
        with pytest.raises(IntegrityError):
            Tag.objects.create(
                user=user,
                name="Python",  # Duplicate name for same user
                color="#EF4444"
            )

    def test_different_users_can_have_same_tag_name(self, user, django_user_model):
        """Test that different users can have tags with the same name"""
        # Create second user
        user2 = django_user_model.objects.create_user(
            username="testuser2",
            reddit_id="reddit_user_2"
        )

        # User 1 creates a tag
        tag1 = Tag.objects.create(
            user=user,
            name="Python",
            color="#3B82F6"
        )

        # User 2 can create a tag with the same name
        tag2 = Tag.objects.create(
            user=user2,
            name="Python",
            color="#EF4444"
        )

        assert tag1.name == tag2.name
        assert tag1.user != tag2.user
        assert tag1.id != tag2.id

    def test_tag_ordering(self, user):
        """Test that tags are ordered alphabetically by name"""
        # Create tags in random order
        Tag.objects.create(user=user, name="Zebra")
        Tag.objects.create(user=user, name="Apple")
        Tag.objects.create(user=user, name="Mango")

        tags = Tag.objects.filter(user=user)
        tag_names = [tag.name for tag in tags]

        assert tag_names == ["Apple", "Mango", "Zebra"]

    def test_tag_cascade_delete_with_user(self, user):
        """Test that tags are deleted when user is deleted"""
        # Create tags
        Tag.objects.create(user=user, name="Tag1")
        Tag.objects.create(user=user, name="Tag2")

        user_id = user.id
        assert Tag.objects.filter(user_id=user_id).count() == 2

        # Delete user
        user.delete()

        # Tags should be deleted
        assert Tag.objects.filter(user_id=user_id).count() == 0

    def test_tag_with_posts(self, user, saved_post):
        """Test tag relationship with posts"""
        tag = Tag.objects.create(
            user=user,
            name="Important",
            color="#EF4444"
        )

        # Add tag to post
        saved_post.tags.add(tag)

        # Check relationship
        assert tag.posts.count() == 1
        assert saved_post.tags.count() == 1
        assert tag in saved_post.tags.all()
        assert saved_post in tag.posts.all()

    def test_tag_deletion_removes_from_posts(self, user, saved_post):
        """Test that deleting a tag removes it from all posts"""
        tag = Tag.objects.create(
            user=user,
            name="ToDelete",
            color="#F59E0B"
        )

        # Add tag to post
        saved_post.tags.add(tag)
        assert saved_post.tags.count() == 1

        # Delete tag
        tag.delete()

        # Tag should be removed from post
        saved_post.refresh_from_db()
        assert saved_post.tags.count() == 0
