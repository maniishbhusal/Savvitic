"""
API views for tags app.
"""

import logging
import random
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.http import Http404

from .models import Tag
from .serializers import TagSerializer, TagWithCountSerializer
from posts.models import SavedPost

logger = logging.getLogger(__name__)

# Color palette for random tag colors
COLOR_PALETTE = [
    '#3B82F6',  # Blue
    '#EF4444',  # Red
    '#10B981',  # Green
    '#F59E0B',  # Amber
    '#8B5CF6',  # Purple
    '#EC4899',  # Pink
    '#06B6D4',  # Cyan
    '#F97316',  # Orange
    '#14B8A6',  # Teal
    '#6366F1',  # Indigo
]

MAX_TAGS_PER_USER = 50


class TagListCreateView(APIView):
    """
    GET /api/tags/ - List user's tags with post counts
    POST /api/tags/ - Create a new tag
    """

    def get(self, request):
        """List all tags for the authenticated user"""
        try:
            tags = Tag.objects.filter(user=request.user)
            serializer = TagWithCountSerializer(tags, many=True)

            logger.info(
                f"User {request.user.id} retrieved {tags.count()} tags",
                extra={'user_id': request.user.id}
            )

            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(
                f"Error retrieving tags: {str(e)}",
                exc_info=True,
                extra={'user_id': request.user.id}
            )
            return Response(
                {'error': 'Failed to retrieve tags', 'code': 'TAG_RETRIEVAL_ERROR'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def post(self, request):
        """Create a new tag"""
        try:
            # Check if user has reached the max tags limit
            current_tags_count = Tag.objects.filter(user=request.user).count()
            if current_tags_count >= MAX_TAGS_PER_USER:
                return Response(
                    {
                        'error': f'Maximum {MAX_TAGS_PER_USER} tags allowed per user',
                        'code': 'MAX_TAGS_EXCEEDED'
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Set default random color if not provided
            data = request.data.copy()
            if 'color' not in data or not data['color']:
                data['color'] = random.choice(COLOR_PALETTE)

            serializer = TagSerializer(data=data, context={'request': request})

            if serializer.is_valid():
                tag = serializer.save()
                logger.info(
                    f"User {request.user.id} created tag: {tag.name}",
                    extra={'user_id': request.user.id, 'tag_id': tag.id}
                )
                return Response(serializer.data, status=status.HTTP_201_CREATED)

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            logger.error(
                f"Error creating tag: {str(e)}",
                exc_info=True,
                extra={'user_id': request.user.id}
            )
            return Response(
                {'error': 'Failed to create tag', 'code': 'TAG_CREATE_ERROR'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TagDetailView(APIView):
    """
    PATCH /api/tags/{id}/ - Update tag
    DELETE /api/tags/{id}/ - Delete tag
    """

    def patch(self, request, tag_id):
        """Update a tag (name or color)"""
        try:
            tag = get_object_or_404(Tag, id=tag_id, user=request.user)

            serializer = TagSerializer(
                tag,
                data=request.data,
                partial=True,
                context={'request': request}
            )

            if serializer.is_valid():
                serializer.save()
                logger.info(
                    f"User {request.user.id} updated tag {tag_id}",
                    extra={'user_id': request.user.id, 'tag_id': tag_id}
                )
                return Response(serializer.data, status=status.HTTP_200_OK)

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        except Http404:
            raise
        except Exception as e:
            logger.error(
                f"Error updating tag: {str(e)}",
                exc_info=True,
                extra={'user_id': request.user.id, 'tag_id': tag_id}
            )
            return Response(
                {'error': 'Failed to update tag', 'code': 'TAG_UPDATE_ERROR'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, tag_id):
        """Delete a tag (removes from all posts)"""
        try:
            tag = get_object_or_404(Tag, id=tag_id, user=request.user)
            tag_name = tag.name

            # Django will automatically remove the tag from all posts
            # due to the ManyToMany relationship
            tag.delete()

            logger.info(
                f"User {request.user.id} deleted tag: {tag_name}",
                extra={'user_id': request.user.id, 'tag_id': tag_id}
            )

            return Response(
                {'message': f'Tag "{tag_name}" deleted successfully'},
                status=status.HTTP_200_OK
            )

        except Http404:
            raise
        except Exception as e:
            logger.error(
                f"Error deleting tag: {str(e)}",
                exc_info=True,
                extra={'user_id': request.user.id, 'tag_id': tag_id}
            )
            return Response(
                {'error': 'Failed to delete tag', 'code': 'TAG_DELETE_ERROR'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class PostTagsView(APIView):
    """
    POST /api/posts/{post_id}/tags/ - Add tags to post (bulk)
    DELETE /api/posts/{post_id}/tags/{tag_id}/ - Remove tag from post
    """

    def post(self, request, post_id):
        """Add multiple tags to a post"""
        try:
            post = get_object_or_404(
                SavedPost,
                id=post_id,
                user=request.user,
                is_deleted=False
            )

            tag_ids = request.data.get('tag_ids', [])

            if not tag_ids:
                return Response(
                    {'error': 'tag_ids field is required', 'code': 'MISSING_TAG_IDS'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if not isinstance(tag_ids, list):
                return Response(
                    {'error': 'tag_ids must be a list', 'code': 'INVALID_TAG_IDS'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Get tags that belong to the user
            tags = Tag.objects.filter(id__in=tag_ids, user=request.user)

            if tags.count() != len(tag_ids):
                return Response(
                    {
                        'error': 'Some tag IDs are invalid or do not belong to you',
                        'code': 'INVALID_TAG_IDS'
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Add tags to post (uses set to replace all existing tags)
            # Use add() to append instead
            post.tags.add(*tags)

            logger.info(
                f"User {request.user.id} added {len(tag_ids)} tags to post {post_id}",
                extra={'user_id': request.user.id, 'post_id': post_id}
            )

            # Return updated tags list
            serializer = TagSerializer(post.tags.all(), many=True)
            return Response(
                {'tags': serializer.data},
                status=status.HTTP_200_OK
            )

        except Http404:
            raise
        except Exception as e:
            logger.error(
                f"Error adding tags to post: {str(e)}",
                exc_info=True,
                extra={'user_id': request.user.id, 'post_id': post_id}
            )
            return Response(
                {'error': 'Failed to add tags to post', 'code': 'TAG_ADD_ERROR'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, post_id, tag_id):
        """Remove a tag from a post"""
        try:
            post = get_object_or_404(
                SavedPost,
                id=post_id,
                user=request.user,
                is_deleted=False
            )

            tag = get_object_or_404(Tag, id=tag_id, user=request.user)

            # Remove tag from post
            post.tags.remove(tag)

            logger.info(
                f"User {request.user.id} removed tag {tag_id} from post {post_id}",
                extra={'user_id': request.user.id, 'post_id': post_id, 'tag_id': tag_id}
            )

            # Return updated tags list
            serializer = TagSerializer(post.tags.all(), many=True)
            return Response(
                {'tags': serializer.data},
                status=status.HTTP_200_OK
            )

        except Http404:
            raise
        except Exception as e:
            logger.error(
                f"Error removing tag from post: {str(e)}",
                exc_info=True,
                extra={'user_id': request.user.id, 'post_id': post_id, 'tag_id': tag_id}
            )
            return Response(
                {'error': 'Failed to remove tag from post', 'code': 'TAG_REMOVE_ERROR'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TagSuggestionsView(APIView):
    """
    GET /api/tags/suggestions/ - Tag autocomplete (search by name)
    """

    def get(self, request):
        """Search tags by name for autocomplete"""
        try:
            query = request.query_params.get('q', '').strip()

            if not query:
                # Return all tags if no query
                tags = Tag.objects.filter(user=request.user)
            else:
                # Case-insensitive search
                tags = Tag.objects.filter(
                    user=request.user,
                    name__icontains=query
                )

            serializer = TagWithCountSerializer(tags, many=True)

            logger.info(
                f"User {request.user.id} searched tags with query: '{query}'",
                extra={'user_id': request.user.id}
            )

            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(
                f"Error searching tags: {str(e)}",
                exc_info=True,
                extra={'user_id': request.user.id}
            )
            return Response(
                {'error': 'Failed to search tags', 'code': 'TAG_SEARCH_ERROR'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
