# CLAUDE.md

This file provides guidance to Claude Code when working with this repository.

## Project Context

**Savvitic is a production SaaS application preparing for launch.** Write enterprise-grade code with focus on security, scalability, and maintainability.

**Product:** Search engine for Reddit saved posts with tagging, categorization, and reminders.

**Tech Stack:**
- Backend: Django 5.2.7 + DRF + JWT (SimpleJWT) + Celery + Redis
- Frontend: React 18 + TypeScript + Vite + shadcn/ui
- Auth: Reddit OAuth 2.0
- DB: SQLite (dev), PostgreSQL (prod)
- Subscriptions: FREE (100 posts, 1 reminder) / PREMIUM (unlimited)

## Code Standards

### Non-Negotiable Rules

1. **Security First**
   - Never expose secrets in code/logs
   - Validate ALL user inputs (SQL injection, XSS, CSRF)
   - Use parameterized queries only
   - Environment variables for config
   - Rate limiting on auth endpoints

2. **Error Handling**
   - Catch specific exceptions (no bare try/except)
   - Use `logging` module (never `print()`)
   - Log levels: INFO (success), WARNING (expected failures), ERROR (unexpected)
   - Include context: `extra={'user_id': user.id}`, use `exc_info=True`
   - Return structured errors: `{'error': 'message', 'code': 'ERROR_CODE'}`

3. **Performance**
   - Use `select_related`/`prefetch_related` (avoid N+1 queries)
   - Implement pagination for all lists
   - React Query for data caching

4. **Testing**
   - Write tests for business logic and API endpoints
   - Test edge cases: expired tokens, invalid inputs, API failures
   - All tests must pass before committing

5. **Code Organization**
   - DRY principle, Single Responsibility
   - Functions < 50 lines
   - Meaningful variable names
   - Remove dead code before committing

## Development Commands

### Backend
```bash
cd backend
python manage.py runserver          # Dev server (http://127.0.0.1:8000)
python manage.py makemigrations     # Create migrations
python manage.py migrate            # Apply migrations
python -m pytest                    # Run all tests (92 tests: 51 auth + 41 subscriptions)
python -m pytest authentication/    # Run auth tests (51 tests)
python -m pytest subscriptions/     # Run subscription tests (41 tests)
ruff check . && ruff format .       # Lint and format
```

### Frontend
```bash
cd frontend
npm run dev                         # Dev server (http://localhost:8080)
npm run build                       # Production build
npm run lint                        # Lint code
```

## Architecture

### Authentication Flow
1. User clicks "Connect Reddit" → `/api/auth/reddit/login/`
2. Backend generates OAuth state (CSRF protection), returns Reddit URL
3. User authorizes on Reddit
4. Reddit redirects to `/api/auth/reddit/callback/` with code + state
5. Backend validates state, exchanges code for tokens, creates/updates user
6. Backend redirects to frontend with JWT tokens
7. Frontend stores tokens, fetches user profile

**Key Features:**
- JWT tokens: 60min access, 7-day refresh, rotating on refresh, blacklisted after logout
- Reddit tokens: Auto-refresh 5 minutes before expiration
- CSRF protection via OAuth state (10-min expiration, single-use)

### Custom User Model
Located: `backend/authentication/models.py`

**Fields:** `reddit_id`, `reddit_access_token`, `reddit_refresh_token`, `reddit_token_expires_at`

**Properties:** `has_reddit_auth`, `is_reddit_token_expired`, `needs_reddit_token_refresh`

**Methods:** `refresh_reddit_token()`

**Relationship:** OneToOne with `UserSubscription` (auto-created via signal)

### Posts System
Located: `backend/posts/models.py`

**SavedPost Model:**
- Fields: `reddit_post_id` (unique), `title`, `content`, `author`, `subreddit`, `post_type`, `url`, `thumbnail`, `score`, `num_comments`, `reddit_created_at`, `saved_at`, `notes`, `tags` (ManyToMany), `is_deleted`
- Indexes: `[user, -saved_at]`, `[user, subreddit]`, `reddit_post_id`, `is_deleted`
- Methods: `soft_delete()` - Soft delete posts instead of hard deletion

**ImportJob Model:**
- Tracks status of background Reddit import jobs
- Fields: `user`, `status` (PENDING/IN_PROGRESS/COMPLETED/FAILED), `total_items`, `processed_items`, `failed_items`, `started_at`, `completed_at`, `error_message`, `estimated_time_remaining`
- Properties: `progress_percentage`, `is_complete`
- Methods: `mark_started()`, `mark_completed()`, `mark_failed(error_msg)`, `update_progress(count, estimated_time)`

**Reddit API Client:** `backend/posts/reddit_client.py`
- `RedditAPIClient(access_token)` - Client for fetching Reddit saved posts
- Methods:
  - `fetch_saved_posts(username, limit, after)` - Fetch paginated saved posts
  - `get_post_details(post_id)` - Get single post details
- Features: Rate limiting (1 req/sec), exponential backoff, pagination support
- Static method: `parse_reddit_post_data(reddit_json)` - Parse Reddit API response

**Celery Import Task:** `backend/posts/tasks.py`
- `import_reddit_saves_task(user_id, import_job_id)` - Background task for importing saved posts
- Features:
  - Checks subscription limits before importing
  - Fetches posts in batches (100 per request)
  - Updates ImportJob progress in real-time
  - Handles rate limiting and errors gracefully
  - Uses `update_or_create` to avoid duplicates
  - Updates subscription posts_count on completion

**API Endpoints:**
- `GET /api/posts/` - List posts (paginated, 20/page, filters: subreddit, post_type, search)
- `GET /api/posts/{id}/` - Get single post details
- `PATCH /api/posts/{id}/` - Update post notes
- `DELETE /api/posts/{id}/` - Soft delete post
- `GET /api/posts/search/?q=query` - Search posts by title/content
- `POST /api/posts/import/` - Trigger import (checks subscription limit)
- `GET /api/posts/import/status/` - Get latest import job status

### Tags System
Located: `backend/tags/models.py`

**Tag Model:**
- Fields: `user`, `name` (max 50 chars), `color` (hex), `created_at`
- Unique constraint: `user + name`
- Index: `[user, name]`
- Max 50 tags per user (FREE and PREMIUM)
- Default colors: 10 predefined colors (Blue, Red, Green, etc.)

**API Endpoints:**
- `GET /api/tags/` - List user's tags with post counts
- `POST /api/tags/` - Create tag (validates uniqueness, max limit)
- `PATCH /api/tags/{id}/` - Update tag name or color
- `DELETE /api/tags/{id}/` - Delete tag (removes from all posts)
- `GET /api/tags/suggestions/?q=query` - Tag autocomplete search
- `POST /api/posts/{post_id}/tags/` - Bulk add tags to post (`{"tag_ids": [1, 2]}`)
- `DELETE /api/posts/{post_id}/tags/{tag_id}/` - Remove tag from post

**Serializers:**
- `TagSerializer` - Basic CRUD with validation
- `TagWithCountSerializer` - Includes post count (excludes deleted posts)

### Subscription System
Located: `backend/subscriptions/models.py`

**Tiers:**
- FREE: 100 posts, 1 reminder
- PREMIUM: Unlimited (posts_limit=-1, reminders_limit=-1)

**Key Methods:**
- `can_import_more_posts(count=1)` - Check if user can import
- `can_create_reminder()` - Check if user can create reminder
- `increment_posts_count(count=1)` - Track post imports
- `increment_reminders_count()` / `decrement_reminders_count()` - Track reminders
- `get_usage_percentage()` - Usage stats for frontend
- `upgrade_to_premium()` / `downgrade_to_free()` - Tier management

**Decorators:** Use `@require_posts_limit` and `@require_reminders_limit` on views to enforce limits

**API Endpoints:**
- `GET /api/subscriptions/usage/` - Current usage stats
- `GET /api/subscriptions/me/` - Subscription details

**Auto-Creation:** UserSubscription automatically created when User is created (via signal)

### Frontend Architecture

**Files:**
- `contexts/AuthContext.tsx` - Global auth state, auto token refresh
- `lib/api.ts` - Axios with JWT interceptors, race condition prevention
- `lib/auth.ts` - Token management utilities

**Routing:** `/` (public), `/auth/callback` (OAuth), `/dashboard` (protected)

## Testing

### Backend (pytest + pytest-django)

**Test Files:**

Authentication (51 tests):
- `test_authentication.py` - JWT auth, logout, token blacklisting (14 tests)
- `test_reddit_oauth.py` - OAuth flow, CSRF protection (17 tests)
- `test_reddit_token_refresh.py` - Token refresh logic (20 tests)

Subscriptions (41 tests):
- `test_models.py` - Model logic, tier limits, usage tracking (18 tests)
- `test_api.py` - API endpoints, limit enforcement (13 tests)
- `test_signals.py` - Auto-creation of subscriptions (3 tests)
- `test_decorators.py` - Decorator limit checks (7 tests)

**Common Fixtures (conftest.py):**
- `api_client`, `authenticated_client` - API clients
- `user` - User with auto-created FREE subscription
- `user_with_reddit`, `user_with_expired_reddit_token` - User fixtures
- `saved_post` - SavedPost for testing tags/posts
- `mock_reddit_api` - Mocked Reddit responses

**Important:** All users have auto-created subscriptions via signal. In tests, use `user.subscription` to access/modify subscription instead of creating new ones.

**Example Test:**
```python
import pytest

@pytest.mark.django_db
class TestMyFeature:
    def test_something(self, authenticated_client, user):
        """Test description"""
        response = authenticated_client.get('/api/endpoint/')
        assert response.status_code == 200
```

Posts (63 tests):
- `test_models.py` - SavedPost and ImportJob models (13 tests)
- `test_reddit_client.py` - Reddit API client, rate limiting (24 tests)
- `test_tasks.py` - Celery import task, batch processing (11 tests)
- `test_api.py` - API endpoints for posts (15 tests)

Tags (47 tests):
- `test_models.py` - Tag model, relationships, constraints (10 tests)
- `test_api.py` - CRUD, post-tag associations, suggestions (37 tests)

**Run Tests:**
```bash
python -m pytest                    # All tests (202 tests: 51 auth + 41 subscriptions + 63 posts + 47 tags)
python -m pytest -v                 # Verbose
python -m pytest -k "test_name"     # Specific test
python -m pytest tags/              # Only tags tests (47 tests)
python -m pytest posts/             # Only posts tests (63 tests)
python -m pytest subscriptions/     # Only subscription tests (41 tests)
```

## Key Patterns

### Importing Reddit Saved Posts

**Triggering an import:**
```python
from posts.tasks import import_reddit_saves_task
from posts.models import ImportJob

# Create import job
import_job = ImportJob.objects.create(
    user=request.user,
    status="PENDING",
    total_items=0
)

# Trigger background task
task = import_reddit_saves_task.delay(request.user.id, import_job.id)

# Return job ID for status polling
return Response({
    "job_id": import_job.id,
    "task_id": task.id
})
```

**Checking subscription limit:**
```python
# Check if user can import more posts
if not request.user.subscription.can_import_more_posts():
    from subscriptions.exceptions import UsageLimitExceeded
    raise UsageLimitExceeded(limit_type="posts")
```

### Enforcing Subscription Limits

**Manual limit checking (preferred for APIView methods):**
```python
from subscriptions.exceptions import UsageLimitExceeded

class ImportPostsView(APIView):
    def post(self, request):
        # Check limit before processing
        if not request.user.subscription.can_import_more_posts():
            raise UsageLimitExceeded(limit_type="posts")
        # Import logic here
        request.user.subscription.increment_posts_count(count=imported_count)
        return Response(data)

class CreateReminderView(APIView):
    @require_reminders_limit
    def post(self, request):
        # Create reminder - decorator checks limits first
        request.user.subscription.increment_reminders_count()
        return Response(data)
```

**Or check manually:**
```python
if not request.user.subscription.can_import_more_posts(count=batch_size):
    raise UsageLimitExceeded(limit_type='posts')
```

### Building Reddit API Features

**Use token refresh utilities:**
```python
from authentication.utils import EnsureRedditTokenMixin

class MyRedditView(EnsureRedditTokenMixin, APIView):
    def get(self, request):
        # Token guaranteed fresh here
        reddit_token = request.user.reddit_access_token
```

### API Endpoint Template

```python
import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger(__name__)

class MyEndpoint(APIView):
    def get(self, request):
        try:
            logger.info(f"User {request.user.id} performed action")
            return Response(data, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"Error: {str(e)}", exc_info=True,
                        extra={'user_id': request.user.id})
            return Response(
                {'error': 'Message', 'code': 'ERROR_CODE'},
                status=status.HTTP_400_BAD_REQUEST
            )
```

### React Component Template

```typescript
import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';

export const MyComponent = ({ userId }: { userId: string }) => {
  const { data, isLoading, error } = useQuery({
    queryKey: ['myData', userId],
    queryFn: async () => {
      const response = await api.get(`/endpoint/${userId}`);
      return response.data;
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  if (isLoading) return <div>Loading...</div>;
  if (error) return <div>Error loading data.</div>;

  return <div>{/* Component content */}</div>;
};
```

### Using Posts Hooks in Frontend

**Fetching posts with filters:**
```typescript
import { usePosts } from '@/hooks/usePosts';

const PostsPage = () => {
  const { data, isLoading, error } = usePosts({
    subreddit: 'reactjs',
    post_type: 'link',
    page: 1
  });

  if (isLoading) return <div>Loading posts...</div>;
  if (error) return <div>Error: {error.message}</div>;

  return (
    <div>
      {data?.results.map(post => (
        <PostCard key={post.id} post={post} />
      ))}
    </div>
  );
};
```

**Importing posts with progress tracking:**
```typescript
import { useImportPosts, useImportStatus } from '@/hooks/usePosts';

const ImportButton = () => {
  const importMutation = useImportPosts();
  const { data: importStatus } = useImportStatus(
    importMutation.isSuccess, // Enable polling after import starts
    5000 // Poll every 5 seconds
  );

  const handleImport = () => {
    importMutation.mutate();
  };

  return (
    <div>
      <button onClick={handleImport} disabled={importMutation.isPending}>
        Import Reddit Saves
      </button>
      {importStatus?.status === 'IN_PROGRESS' && (
        <ProgressBar
          percentage={importStatus.progress_percentage}
          processed={importStatus.processed_items}
          total={importStatus.total_items}
        />
      )}
    </div>
  );
};
```

**Updating post notes:**
```typescript
import { useUpdatePostNotes } from '@/hooks/usePosts';

const PostDetail = ({ postId }: { postId: number }) => {
  const updateNotes = useUpdatePostNotes();
  const [notes, setNotes] = useState('');

  const handleSave = () => {
    updateNotes.mutate({ postId, notes });
  };

  return (
    <div>
      <textarea value={notes} onChange={(e) => setNotes(e.target.value)} />
      <button onClick={handleSave} disabled={updateNotes.isPending}>
        Save Notes
      </button>
    </div>
  );
};
```

## Environment Variables

### Backend (.env)
```
REDDIT_CLIENT_ID=<your_client_id>
REDDIT_CLIENT_SECRET=<your_client_secret>
REDDIT_REDIRECT_URI=http://127.0.0.1:8000/api/auth/reddit/callback/
FRONTEND_URL=http://localhost:8080
SECRET_KEY=<django_secret_key>
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:8080
```

### Frontend (.env)
```
VITE_API_URL=http://localhost:8000/api
```

## Common Pitfalls

1. **Don't** expose user data across tenants - filter by `request.user`
2. **Don't** trust frontend validation - always validate on backend
3. **Don't** use `print()` - use `logging` module
4. **Don't** make API calls in loops - batch or use joins
5. **Don't** ignore database migrations - create after model changes
6. **Don't** use `.get()` without try/except - use `.filter().first()`

## Production Checklist

**Before Deploying:**
- [ ] No `print()` or `console.log` (use logging)
- [ ] All error responses have error codes
- [ ] Tests written and passing
- [ ] User inputs validated
- [ ] No secrets in code
- [ ] Database queries optimized
- [ ] Pagination implemented

## Production Deployment

1. Environment variables - Use `.env.production`
2. Database - Migrate to PostgreSQL
3. Static files - Configure WhiteNoise/CDN
4. HTTPS - Set `SECURE_SSL_REDIRECT=True`
5. Session security - `SESSION_COOKIE_SECURE=True`
6. Error tracking - Configure Sentry
7. Monitoring - Health check endpoint
8. Backups - Automated daily backups
9. Rate limiting - Configure Django RateLimiting
10. Caching - Set up Redis

## Notes

- Use Context7 for up-to-date library docs
- Check `backend/authentication/test_*.py` for test examples
- Follow patterns in `conftest.py` when writing new tests
- Admin panel: http://127.0.0.1:8000/admin/
- API docs: http://127.0.0.1:8000/api/docs/
- Look at `docs/TODOS.md`, it has all the MVP details listed step by step. I’ll give you the tasks — you’ll complete each one and mark it with an ‘x’ once it’s done.
- Base settings is on config/base.py, developmental settings on config/development.py and production related settings on config/production.py