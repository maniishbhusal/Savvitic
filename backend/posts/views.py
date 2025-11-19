"""
API views for posts app.
"""

import logging
from django.db.models import Q
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination

from authentication.permissions import IsEmailVerified
from .models import SavedPost, ImportJob
from .serializers import (
    SavedPostSerializer,
    SavedPostDetailSerializer,
    ImportJobSerializer,
)
from .tasks import import_reddit_saves_task

logger = logging.getLogger(__name__)


class PostsPagination(PageNumberPagination):
    """Custom pagination for posts - 20 items per page"""

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class PostsListView(APIView):
    """
    GET /api/posts/ - List user's saved posts with filters and pagination
    """

    permission_classes = [IsAuthenticated]
    pagination_class = PostsPagination

    def get(self, request):
        """List posts with optional filters"""
        try:
            # Base queryset - only user's posts, exclude deleted
            queryset = SavedPost.objects.filter(
                user=request.user, is_deleted=False
            ).select_related("user").prefetch_related("tags")

            # Apply filters from query params
            subreddit = request.query_params.get("subreddit")
            if subreddit:
                queryset = queryset.filter(subreddit__iexact=subreddit)

            post_type = request.query_params.get("post_type")
            if post_type:
                queryset = queryset.filter(post_type=post_type)

            # Filter by tag
            tag = request.query_params.get("tag")
            if tag:
                queryset = queryset.filter(tags__id=tag)

            # Search in title, content, and notes
            search = request.query_params.get("search")
            if search:
                queryset = queryset.filter(
                    Q(title__icontains=search) | Q(content__icontains=search) | Q(notes__icontains=search)
                )

            # Order by reddit_created_at (newest Reddit posts first)
            queryset = queryset.order_by("-reddit_created_at")

            # For FREE tier users, limit to subscription limit (show most recent posts only)
            # This prevents showing excess posts after downgrade from PREMIUM
            if request.user.subscription.tier == 'FREE':
                limit = request.user.subscription.posts_limit
                if limit > 0:  # -1 means unlimited
                    queryset = queryset[:limit]

            # Paginate
            paginator = self.pagination_class()
            page = paginator.paginate_queryset(queryset, request)

            if page is not None:
                serializer = SavedPostSerializer(page, many=True)
                return paginator.get_paginated_response(serializer.data)

            # Fallback if pagination disabled
            serializer = SavedPostSerializer(queryset, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(
                f"Error listing posts: {str(e)}",
                exc_info=True,
                extra={"user_id": request.user.id},
            )
            return Response(
                {"error": "Failed to fetch posts", "code": "FETCH_POSTS_FAILED"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class PostDetailView(APIView):
    """
    GET /api/posts/{id}/ - Get single post details
    PATCH /api/posts/{id}/ - Update post notes
    DELETE /api/posts/{id}/ - Soft delete post
    """

    permission_classes = [IsAuthenticated]

    def get_object(self, request, post_id):
        """Get post object ensuring it belongs to user"""
        try:
            return SavedPost.objects.get(
                id=post_id, user=request.user, is_deleted=False
            )
        except SavedPost.DoesNotExist:
            return None

    def get(self, request, post_id):
        """Get post details"""
        post = self.get_object(request, post_id)
        if not post:
            return Response(
                {"error": "Post not found", "code": "POST_NOT_FOUND"},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = SavedPostDetailSerializer(post)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request, post_id):
        """Update post notes"""
        post = self.get_object(request, post_id)
        if not post:
            return Response(
                {"error": "Post not found", "code": "POST_NOT_FOUND"},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Only allow updating notes
        serializer = SavedPostDetailSerializer(
            post, data={"notes": request.data.get("notes", "")}, partial=True
        )

        if serializer.is_valid():
            serializer.save()
            logger.info(
                f"Updated notes for post {post_id}",
                extra={"user_id": request.user.id, "post_id": post_id},
            )
            return Response(serializer.data, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, post_id):
        """Soft delete post"""
        post = self.get_object(request, post_id)
        if not post:
            return Response(
                {"error": "Post not found", "code": "POST_NOT_FOUND"},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            post.soft_delete()
            logger.info(
                f"Soft deleted post {post_id}",
                extra={"user_id": request.user.id, "post_id": post_id},
            )
            return Response(
                {"message": "Post deleted successfully"}, status=status.HTTP_200_OK
            )
        except Exception as e:
            logger.error(
                f"Error deleting post: {str(e)}",
                exc_info=True,
                extra={"user_id": request.user.id, "post_id": post_id},
            )
            return Response(
                {"error": "Failed to delete post", "code": "DELETE_FAILED"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class PostSearchView(APIView):
    """
    GET /api/posts/search/ - Full-text search in posts
    """

    permission_classes = [IsAuthenticated]
    pagination_class = PostsPagination

    def get(self, request):
        """Search posts by query"""
        query = request.query_params.get("q", "").strip()

        if not query:
            return Response(
                {"error": "Search query is required", "code": "QUERY_REQUIRED"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            # Basic text search (can be upgraded to PostgreSQL full-text search later)
            queryset = SavedPost.objects.filter(
                user=request.user, is_deleted=False
            ).filter(Q(title__icontains=query) | Q(content__icontains=query) | Q(notes__icontains=query))

            # Apply additional filters
            subreddit = request.query_params.get("subreddit")
            if subreddit:
                queryset = queryset.filter(subreddit__iexact=subreddit)

            post_type = request.query_params.get("post_type")
            if post_type:
                queryset = queryset.filter(post_type=post_type)

            # Order by relevance (title matches first, then content)
            # For now, just order by reddit_created_at (newest first)
            queryset = queryset.order_by("-reddit_created_at")

            # Paginate
            paginator = self.pagination_class()
            page = paginator.paginate_queryset(queryset, request)

            if page is not None:
                serializer = SavedPostSerializer(page, many=True)
                return paginator.get_paginated_response(serializer.data)

            serializer = SavedPostSerializer(queryset, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(
                f"Error searching posts: {str(e)}",
                exc_info=True,
                extra={"user_id": request.user.id, "query": query},
            )
            return Response(
                {"error": "Search failed", "code": "SEARCH_FAILED"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class ImportPostsView(APIView):
    """
    POST /api/posts/import/ - Trigger Reddit saves import

    Requires:
    - User authentication
    - Verified email address
    """

    permission_classes = [IsAuthenticated, IsEmailVerified]

    def post(self, request):
        """Trigger import of Reddit saved posts"""
        from subscriptions.exceptions import UsageLimitExceeded

        try:
            # Get incremental parameter from request body (default: False for full import)
            incremental = request.data.get('incremental', False)

            # Check subscription limit first
            if not request.user.subscription.can_import_more_posts():
                raise UsageLimitExceeded(limit_type="posts")

            # Check if user has Reddit auth
            if not request.user.has_reddit_auth:
                return Response(
                    {
                        "error": "Reddit authentication required",
                        "code": "NO_REDDIT_AUTH",
                    },
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            # Check if there's already an active import job
            active_job = (
                ImportJob.objects.filter(
                    user=request.user, status__in=["PENDING", "IN_PROGRESS"]
                )
                .order_by("-created_at")
                .first()
            )

            if active_job:
                return Response(
                    {
                        "error": "Import already in progress",
                        "code": "IMPORT_IN_PROGRESS",
                        "job_id": active_job.id,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Create new import job
            import_job = ImportJob.objects.create(
                user=request.user, status="PENDING", total_items=0
            )

            # Trigger Celery task with incremental parameter
            task = import_reddit_saves_task.delay(
                request.user.id, import_job.id, incremental
            )

            sync_type = "incremental" if incremental else "full"
            logger.info(
                f"Started {sync_type} import job {import_job.id} for user {request.user.username}",
                extra={
                    "user_id": request.user.id,
                    "job_id": import_job.id,
                    "task_id": task.id,
                    "incremental": incremental,
                },
            )

            return Response(
                {
                    "message": f"{sync_type.capitalize()} import started successfully",
                    "job_id": import_job.id,
                    "task_id": task.id,
                    "incremental": incremental,
                },
                status=status.HTTP_202_ACCEPTED,
            )

        except UsageLimitExceeded as e:
            logger.warning(
                f"Import rejected due to usage limit: {str(e)}",
                extra={"user_id": request.user.id},
            )
            return Response(
                {"error": str(e), "code": "USAGE_LIMIT_EXCEEDED"},
                status=status.HTTP_402_PAYMENT_REQUIRED,
            )

        except Exception as e:
            logger.error(
                f"Error starting import: {str(e)}",
                exc_info=True,
                extra={"user_id": request.user.id},
            )
            return Response(
                {"error": "Failed to start import", "code": "IMPORT_START_FAILED"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class ImportStatusView(APIView):
    """
    GET /api/posts/import/status/ - Get latest import job status
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get status of latest import job"""
        try:
            # Get latest import job for user
            latest_job = (
                ImportJob.objects.filter(user=request.user)
                .order_by("-created_at")
                .first()
            )

            if not latest_job:
                return Response(
                    {"message": "No import jobs found", "job": None},
                    status=status.HTTP_200_OK,
                )

            serializer = ImportJobSerializer(latest_job)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(
                f"Error fetching import status: {str(e)}",
                exc_info=True,
                extra={"user_id": request.user.id},
            )
            return Response(
                {
                    "error": "Failed to fetch import status",
                    "code": "FETCH_STATUS_FAILED",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
