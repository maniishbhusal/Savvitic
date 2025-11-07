"""
Tests for tags API endpoints.
"""

import pytest
from django.urls import reverse
from rest_framework import status
from tags.models import Tag


@pytest.mark.django_db
class TestTagListCreateView:
    """Tests for GET /api/tags/ and POST /api/tags/"""

    def test_list_tags_empty(self, authenticated_client):
        """Test listing tags when user has no tags"""
        response = authenticated_client.get('/api/tags/')
        assert response.status_code == status.HTTP_200_OK
        assert response.data == []

    def test_list_tags(self, authenticated_client, user):
        """Test listing user's tags"""
        # Create tags
        tag1 = Tag.objects.create(user=user, name="Python", color="#3B82F6")
        tag2 = Tag.objects.create(user=user, name="Django", color="#10B981")

        response = authenticated_client.get('/api/tags/')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 2

        # Check tags are ordered alphabetically
        assert response.data[0]['name'] == "Django"
        assert response.data[1]['name'] == "Python"

    def test_list_tags_includes_post_count(self, authenticated_client, user, saved_post):
        """Test that tag list includes post count"""
        tag = Tag.objects.create(user=user, name="Important", color="#EF4444")
        saved_post.tags.add(tag)

        response = authenticated_client.get('/api/tags/')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1
        assert response.data[0]['post_count'] == 1

    def test_list_tags_only_shows_user_tags(self, authenticated_client, user, django_user_model):
        """Test that users only see their own tags"""
        # Create another user with tags
        other_user = django_user_model.objects.create_user(
            username="otheruser",
            reddit_id="other_reddit_id"
        )
        Tag.objects.create(user=other_user, name="OtherTag")

        # Create tag for authenticated user
        Tag.objects.create(user=user, name="MyTag")

        response = authenticated_client.get('/api/tags/')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1
        assert response.data[0]['name'] == "MyTag"

    def test_create_tag(self, authenticated_client):
        """Test creating a tag"""
        data = {
            'name': 'Python',
            'color': '#3B82F6'
        }
        response = authenticated_client.post('/api/tags/', data)
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['name'] == 'Python'
        assert response.data['color'] == '#3B82F6'
        assert 'id' in response.data
        assert 'created_at' in response.data

    def test_create_tag_with_default_color(self, authenticated_client):
        """Test creating a tag without specifying color"""
        data = {'name': 'JavaScript'}
        response = authenticated_client.post('/api/tags/', data)
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['name'] == 'JavaScript'
        # Should have a default color from palette
        assert response.data['color'].startswith('#')
        assert len(response.data['color']) == 7

    def test_create_tag_duplicate_name(self, authenticated_client, user):
        """Test creating a tag with duplicate name fails"""
        Tag.objects.create(user=user, name="Python")

        data = {'name': 'Python', 'color': '#EF4444'}
        response = authenticated_client.post('/api/tags/', data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_tag_invalid_color(self, authenticated_client):
        """Test creating a tag with invalid color fails"""
        data = {
            'name': 'InvalidColor',
            'color': 'blue'  # Invalid hex format
        }
        response = authenticated_client.post('/api/tags/', data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_tag_empty_name(self, authenticated_client):
        """Test creating a tag with empty name fails"""
        data = {'name': '   ', 'color': '#3B82F6'}
        response = authenticated_client.post('/api/tags/', data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_tag_name_too_long(self, authenticated_client):
        """Test creating a tag with name > 50 chars fails"""
        data = {
            'name': 'A' * 51,  # 51 characters
            'color': '#3B82F6'
        }
        response = authenticated_client.post('/api/tags/', data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_tag_max_limit(self, authenticated_client, user):
        """Test creating tags beyond max limit fails"""
        # Create 50 tags (max limit)
        for i in range(50):
            Tag.objects.create(user=user, name=f"Tag{i}")

        # Try to create 51st tag
        data = {'name': 'Tag51', 'color': '#3B82F6'}
        response = authenticated_client.post('/api/tags/', data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'MAX_TAGS_EXCEEDED' in response.data['code']

    def test_create_tag_unauthenticated(self, api_client):
        """Test creating a tag without authentication fails"""
        data = {'name': 'Python', 'color': '#3B82F6'}
        response = api_client.post('/api/tags/', data)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestTagDetailView:
    """Tests for PATCH /api/tags/{id}/ and DELETE /api/tags/{id}/"""

    def test_update_tag_name(self, authenticated_client, user):
        """Test updating tag name"""
        tag = Tag.objects.create(user=user, name="OldName")

        data = {'name': 'NewName'}
        response = authenticated_client.patch(f'/api/tags/{tag.id}/', data)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['name'] == 'NewName'

        # Verify in database
        tag.refresh_from_db()
        assert tag.name == 'NewName'

    def test_update_tag_color(self, authenticated_client, user):
        """Test updating tag color"""
        tag = Tag.objects.create(user=user, name="Tag", color="#3B82F6")

        data = {'color': '#EF4444'}
        response = authenticated_client.patch(f'/api/tags/{tag.id}/', data)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['color'] == '#EF4444'

        tag.refresh_from_db()
        assert tag.color == '#EF4444'

    def test_update_tag_both_fields(self, authenticated_client, user):
        """Test updating both name and color"""
        tag = Tag.objects.create(user=user, name="OldName", color="#3B82F6")

        data = {'name': 'NewName', 'color': '#10B981'}
        response = authenticated_client.patch(f'/api/tags/{tag.id}/', data)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['name'] == 'NewName'
        assert response.data['color'] == '#10B981'

    def test_update_tag_not_found(self, authenticated_client):
        """Test updating non-existent tag"""
        response = authenticated_client.patch('/api/tags/99999/', {'name': 'Test'})
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_update_other_user_tag(self, authenticated_client, django_user_model):
        """Test updating another user's tag fails"""
        other_user = django_user_model.objects.create_user(
            username="otheruser",
            reddit_id="other_reddit_id"
        )
        tag = Tag.objects.create(user=other_user, name="OtherTag")

        response = authenticated_client.patch(f'/api/tags/{tag.id}/', {'name': 'Hacked'})
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_tag(self, authenticated_client, user):
        """Test deleting a tag"""
        tag = Tag.objects.create(user=user, name="ToDelete")

        response = authenticated_client.delete(f'/api/tags/{tag.id}/')
        assert response.status_code == status.HTTP_200_OK
        assert 'ToDelete' in response.data['message']

        # Verify tag is deleted
        assert not Tag.objects.filter(id=tag.id).exists()

    def test_delete_tag_removes_from_posts(self, authenticated_client, user, saved_post):
        """Test deleting a tag removes it from all posts"""
        tag = Tag.objects.create(user=user, name="ToDelete")
        saved_post.tags.add(tag)

        response = authenticated_client.delete(f'/api/tags/{tag.id}/')
        assert response.status_code == status.HTTP_200_OK

        # Verify tag removed from post
        saved_post.refresh_from_db()
        assert tag not in saved_post.tags.all()

    def test_delete_tag_not_found(self, authenticated_client):
        """Test deleting non-existent tag"""
        response = authenticated_client.delete('/api/tags/99999/')
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_other_user_tag(self, authenticated_client, django_user_model):
        """Test deleting another user's tag fails"""
        other_user = django_user_model.objects.create_user(
            username="otheruser",
            reddit_id="other_reddit_id"
        )
        tag = Tag.objects.create(user=other_user, name="OtherTag")

        response = authenticated_client.delete(f'/api/tags/{tag.id}/')
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert Tag.objects.filter(id=tag.id).exists()


@pytest.mark.django_db
class TestPostTagsView:
    """Tests for POST /api/posts/{post_id}/tags/ and DELETE /api/posts/{post_id}/tags/{tag_id}/"""

    def test_add_tags_to_post(self, authenticated_client, user, saved_post):
        """Test adding multiple tags to a post"""
        tag1 = Tag.objects.create(user=user, name="Tag1")
        tag2 = Tag.objects.create(user=user, name="Tag2")

        data = {'tag_ids': [tag1.id, tag2.id]}
        response = authenticated_client.post(f'/api/posts/{saved_post.id}/tags/', data, format='json')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['tags']) == 2

        # Verify in database
        saved_post.refresh_from_db()
        assert saved_post.tags.count() == 2

    def test_add_single_tag_to_post(self, authenticated_client, user, saved_post):
        """Test adding a single tag to a post"""
        tag = Tag.objects.create(user=user, name="Important")

        data = {'tag_ids': [tag.id]}
        response = authenticated_client.post(f'/api/posts/{saved_post.id}/tags/', data, format='json')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['tags']) == 1
        assert response.data['tags'][0]['name'] == 'Important'

    def test_add_tags_to_post_preserves_existing(self, authenticated_client, user, saved_post):
        """Test adding tags preserves existing tags"""
        existing_tag = Tag.objects.create(user=user, name="Existing")
        saved_post.tags.add(existing_tag)

        new_tag = Tag.objects.create(user=user, name="New")
        data = {'tag_ids': [new_tag.id]}
        response = authenticated_client.post(f'/api/posts/{saved_post.id}/tags/', data, format='json')
        assert response.status_code == status.HTTP_200_OK

        # Should have both tags
        saved_post.refresh_from_db()
        assert saved_post.tags.count() == 2

    def test_add_tags_missing_tag_ids(self, authenticated_client, saved_post):
        """Test adding tags without tag_ids field fails"""
        response = authenticated_client.post(f'/api/posts/{saved_post.id}/tags/', {}, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'MISSING_TAG_IDS' in response.data['code']

    def test_add_tags_invalid_format(self, authenticated_client, saved_post):
        """Test adding tags with invalid format fails"""
        data = {'tag_ids': 'not-a-list'}
        response = authenticated_client.post(f'/api/posts/{saved_post.id}/tags/', data, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'INVALID_TAG_IDS' in response.data['code']

    def test_add_tags_invalid_tag_ids(self, authenticated_client, saved_post):
        """Test adding non-existent tags fails"""
        data = {'tag_ids': [99999]}
        response = authenticated_client.post(f'/api/posts/{saved_post.id}/tags/', data, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'INVALID_TAG_IDS' in response.data['code']

    def test_add_tags_other_user_tags(self, authenticated_client, saved_post, django_user_model):
        """Test adding another user's tags fails"""
        other_user = django_user_model.objects.create_user(
            username="otheruser",
            reddit_id="other_reddit_id"
        )
        other_tag = Tag.objects.create(user=other_user, name="OtherTag")

        data = {'tag_ids': [other_tag.id]}
        response = authenticated_client.post(f'/api/posts/{saved_post.id}/tags/', data, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_add_tags_to_deleted_post(self, authenticated_client, user):
        """Test adding tags to deleted post fails"""
        from posts.models import SavedPost
        deleted_post = SavedPost.objects.create(
            user=user,
            reddit_post_id="deleted123",
            title="Deleted Post",
            author="author",
            subreddit="test",
            reddit_created_at="2024-01-01T00:00:00Z",
            is_deleted=True
        )

        tag = Tag.objects.create(user=user, name="Tag")
        data = {'tag_ids': [tag.id]}
        response = authenticated_client.post(f'/api/posts/{deleted_post.id}/tags/', data, format='json')
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_remove_tag_from_post(self, authenticated_client, user, saved_post):
        """Test removing a tag from a post"""
        tag = Tag.objects.create(user=user, name="ToRemove")
        saved_post.tags.add(tag)

        response = authenticated_client.delete(f'/api/posts/{saved_post.id}/tags/{tag.id}/')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['tags']) == 0

        # Verify in database
        saved_post.refresh_from_db()
        assert tag not in saved_post.tags.all()

    def test_remove_tag_preserves_other_tags(self, authenticated_client, user, saved_post):
        """Test removing one tag preserves other tags"""
        tag1 = Tag.objects.create(user=user, name="Tag1")
        tag2 = Tag.objects.create(user=user, name="Tag2")
        saved_post.tags.add(tag1, tag2)

        response = authenticated_client.delete(f'/api/posts/{saved_post.id}/tags/{tag1.id}/')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['tags']) == 1
        assert response.data['tags'][0]['name'] == 'Tag2'

    def test_remove_tag_not_on_post(self, authenticated_client, user, saved_post):
        """Test removing a tag that's not on the post succeeds"""
        tag = Tag.objects.create(user=user, name="NotOnPost")

        response = authenticated_client.delete(f'/api/posts/{saved_post.id}/tags/{tag.id}/')
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestTagSuggestionsView:
    """Tests for GET /api/tags/suggestions/"""

    def test_suggestions_all_tags(self, authenticated_client, user):
        """Test getting all tags when no query provided"""
        Tag.objects.create(user=user, name="Python")
        Tag.objects.create(user=user, name="Django")

        response = authenticated_client.get('/api/tags/suggestions/')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 2

    def test_suggestions_with_query(self, authenticated_client, user):
        """Test searching tags by query"""
        Tag.objects.create(user=user, name="Python")
        Tag.objects.create(user=user, name="JavaScript")
        Tag.objects.create(user=user, name="Django")

        response = authenticated_client.get('/api/tags/suggestions/?q=py')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1
        assert response.data[0]['name'] == 'Python'

    def test_suggestions_case_insensitive(self, authenticated_client, user):
        """Test search is case-insensitive"""
        Tag.objects.create(user=user, name="Python")

        response = authenticated_client.get('/api/tags/suggestions/?q=PYTHON')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1
        assert response.data[0]['name'] == 'Python'

    def test_suggestions_partial_match(self, authenticated_client, user):
        """Test partial name matching"""
        Tag.objects.create(user=user, name="JavaScript")
        Tag.objects.create(user=user, name="Java")

        response = authenticated_client.get('/api/tags/suggestions/?q=java')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 2

    def test_suggestions_no_results(self, authenticated_client, user):
        """Test search with no results"""
        Tag.objects.create(user=user, name="Python")

        response = authenticated_client.get('/api/tags/suggestions/?q=rust')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 0

    def test_suggestions_only_user_tags(self, authenticated_client, user, django_user_model):
        """Test suggestions only return user's tags"""
        other_user = django_user_model.objects.create_user(
            username="otheruser",
            reddit_id="other_reddit_id"
        )
        Tag.objects.create(user=other_user, name="OtherTag")
        Tag.objects.create(user=user, name="MyTag")

        response = authenticated_client.get('/api/tags/suggestions/')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1
        assert response.data[0]['name'] == 'MyTag'
