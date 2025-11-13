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
python -m pytest                    # Run all tests (227+ tests with reminders)
python -m pytest authentication/    # Run auth tests (51 tests)
python -m pytest subscriptions/     # Run subscription tests (41 tests)
python -m pytest reminders/         # Run reminders tests (25+ tests)
ruff check . && ruff format .       # Lint and format

# Celery (for background tasks and reminders)
celery -A config worker -l info     # Start Celery worker
celery -A config beat -l info       # Start Celery Beat (scheduled tasks)
# Or run both together:
celery -A config worker -B -l info  # Worker + Beat combined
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

**Reddit OAuth Fields:**
- `reddit_id` - Unique Reddit user ID
- `reddit_access_token` - OAuth access token
- `reddit_refresh_token` - OAuth refresh token
- `reddit_token_expires_at` - Token expiration timestamp

**Email Notification Fields (for Reminders):**
- `notification_email` - Optional email for reminder notifications (not required for signup)
- `email_notifications_enabled` - Boolean to enable/disable email notifications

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
- `POST /api/subscriptions/create-checkout/` - Create DodoPayments checkout session
- `POST /api/subscriptions/webhook/` - Handle DodoPayments webhooks
- `POST /api/subscriptions/cancel/` - Cancel subscription
- `GET /api/subscriptions/billing-portal/` - Get billing portal URL

**Auto-Creation:** UserSubscription automatically created when User is created (via signal)

**DodoPayments Integration:**
Located: `backend/subscriptions/dodo_client.py`

The app uses DodoPayments for subscription billing (Stripe alternative). Key components:

- **Client Initialization:**
  ```python
  from subscriptions.dodo_client import get_dodo_client

  client = get_dodo_client()
  # Uses settings: DODO_API_KEY, DODO_ENVIRONMENT (test_mode/live_mode)
  ```

- **Creating Checkout Sessions:**
  ```python
  checkout_url = client.create_checkout_session(
      user=user,
      plan_id=settings.DODO_PREMIUM_PLAN_ID,
      success_url="http://localhost:8080/checkout/success",
      cancel_url="http://localhost:8080/dashboard"
  )
  # Returns checkout URL for user to complete payment
  ```

- **Customer Management:**
  - Automatically creates DodoPayments customer on first checkout
  - Stores `dodo_customer_id` in UserSubscription model
  - Uses `notification_email` if available, otherwise generates placeholder

- **Webhook Verification:**
  ```python
  from subscriptions.utils import verify_dodo_webhook, parse_webhook_event

  # Verify HMAC SHA256 signature (Standard Webhooks spec)
  is_valid = verify_dodo_webhook(request)

  # Parse event data
  event = parse_webhook_event(request)
  # Returns: {'type': 'subscription.created', 'data': {...}, 'id': '...', 'timestamp': '...'}
  ```

- **Webhook Events:**
  - `subscription.created` - Activate premium tier
  - `subscription.updated` - Update subscription details
  - `subscription.canceled` - Downgrade to free tier
  - `payment.succeeded` - Log successful payment
  - `payment.failed` - Notify user of failure

- **Environment Variables:**
  - `DODO_API_KEY` - API key from DodoPayments dashboard
  - `DODO_WEBHOOK_SECRET` - Secret for webhook signature verification
  - `DODO_ENVIRONMENT` - test_mode or live_mode
  - `DODO_PREMIUM_PLAN_ID` - Plan ID for premium subscription

**Model Fields for DodoPayments:**
- `dodo_customer_id` - DodoPayments customer ID
- `dodo_subscription_id` - DodoPayments subscription ID
- `subscription_status` - ACTIVE/CANCELLED/EXPIRED/PAST_DUE
- `current_period_start` / `current_period_end` - Billing period
- `cancel_at_period_end` - Boolean flag for cancellation

### Reminders System
Located: `backend/reminders/models.py`

**Overview:**
Hybrid notification system combining in-app notifications (primary) and optional email notifications (progressive profiling). Reddit OAuth doesn't provide emails, so email collection is optional and prompted after first reminder creation.

**Reminder Model:**
- **Core Fields:** `user`, `post` (FK to SavedPost), `reminder_date`, `message` (max 500 chars)
- **Status Fields:** `is_triggered`, `is_read`, `is_snoozed`, `email_sent_at`
- **Timestamps:** `triggered_at`, `read_at`, `created_at`, `updated_at`
- **Indexes:** `[user, reminder_date]`, `[is_triggered, reminder_date]`, `[user, is_triggered, is_read]`
- **Methods:**
  - `mark_as_triggered()` - Mark reminder as triggered with timestamp
  - `mark_as_read()` - Mark as read (for in-app notifications)
  - `mark_email_sent()` - Track email delivery

**User Model Email Fields** (added to `authentication/models.py`):
- `notification_email` - Optional email for reminders (not required for signup)
- `email_notifications_enabled` - Boolean flag to enable email notifications

**Celery Task Architecture (CRITICAL - Precise Timing):**

The system uses **individual task scheduling** for each reminder instead of periodic checks to ensure exact timing:

```python
# Schedule individual task at exact time (reminders/tasks.py)
def schedule_reminder(reminder):
    """Schedule task to trigger at exact reminder_date"""
    result = trigger_single_reminder.apply_async(
        args=[reminder.id],
        eta=reminder.reminder_date,  # Exact trigger time
        task_id=f"reminder_{reminder.id}_{reminder.reminder_date.timestamp()}",
    )
    return result.id

# Revoke task when reminder updated/deleted
def revoke_reminder_task(reminder):
    """Cancel scheduled task"""
    from celery import current_app
    task_id = f"reminder_{reminder.id}_{reminder.reminder_date.timestamp()}"
    current_app.control.revoke(task_id, terminate=True)

@shared_task(bind=True, max_retries=3)
def trigger_single_reminder(self, reminder_id):
    """Trigger at exact scheduled time"""
    reminder = Reminder.objects.select_related("user", "post").get(id=reminder_id)
    if not reminder.is_triggered:
        reminder.mark_as_triggered()
        # Send email if configured
        if reminder.user.notification_email and reminder.user.email_notifications_enabled:
            send_reminder_email.delay(reminder_id)

# Fallback safety net (runs every 15 minutes via Celery Beat)
@shared_task
def cleanup_missed_reminders():
    """Catch any missed reminders due to system failures"""
    missed = Reminder.objects.filter(is_triggered=False, reminder_date__lte=now())
    for reminder in missed:
        trigger_single_reminder.delay(reminder.id)
```

**Why This Approach:**
- **Problem:** Periodic checks every 15 minutes cause 5-15 minute delays
- **Solution:** Each reminder schedules its own task with `apply_async(eta=reminder_date)`
- **Fallback:** 15-minute periodic task catches missed reminders (safety net only)
- **Task Lifecycle:** Create → Schedule task → Update/Delete → Revoke old task → Reschedule if updated

**API Endpoints:**
- `GET /api/reminders/` - List reminders (filters: upcoming/triggered/all, paginated 20/page)
- `POST /api/reminders/` - Create reminder (checks subscription limit, schedules task)
- `GET /api/reminders/{id}/` - Get reminder details
- `PATCH /api/reminders/{id}/` - Update reminder (reschedules task if date changed)
- `DELETE /api/reminders/{id}/` - Delete reminder (revokes scheduled task)
- `POST /api/reminders/{id}/mark-read/` - Mark as read (for in-app notifications)
- `GET /api/reminders/unread-count/` - Get count of unread triggered reminders (for badge)

**Serializers:**
- `ReminderSerializer` - Basic CRUD with validation (future date check)
- `ReminderListSerializer` - List view with nested post info (optimized)
- `ReminderDetailSerializer` - Full details with all timestamps

**Email Templates:**
- `reminders/templates/email/reminder.html` - Professional HTML email with responsive design
- `reminders/templates/email/reminder.txt` - Plain text fallback
- Context: `username`, `post_title`, `post_subreddit`, `post_url`, `custom_message`, `dashboard_link`, `settings_link`

**Subscription Limits:**
- FREE: 1 active reminder
- PREMIUM: Unlimited reminders
- Enforced via `@require_reminders_limit` decorator on create endpoint
- Counts tracked via `subscription.increment_reminders_count()` / `decrement_reminders_count()`

**Frontend Integration (Completed):**
- **In-app notifications:** Bell icon (NotificationBell) with unread badge count → Notification panel with list of triggered reminders
- **Email collection:** EmailCollectionModal shown after first reminder created (progressive profiling)
- **Notification preferences:** NotificationPreferences component for toggling email notifications
- **Reminder management:**
  - Create reminders: From PostDetail component or from Reminders page (/reminders)
  - View reminders: Dedicated Reminders page with tabs (Upcoming/Triggered/All)
  - Edit/Delete reminders: Via RemindersList component
  - Post detail page: Shows existing reminders with ReminderBadge
- **Components:**
  - `NotificationBell` - Bell icon with unread count badge in header
  - `NotificationPanel` - Dropdown panel showing triggered reminders
  - `NotificationItem` - Individual notification item
  - `ReminderForm` - Form for creating/editing reminders with date/time picker
  - `RemindersList` - Grouped list of reminders with actions (edit/delete)
  - `ReminderBadge` - Badge showing upcoming reminder on post cards
  - `CreateReminderDialog` - Dialog for creating reminder for a specific post
  - `CreateReminderFromList` - Two-step dialog: select post → create reminder
  - `EmailCollectionModal` - Progressive email collection after first reminder
  - `NotificationPreferences` - Email notification settings
- **Routing:**
  - `/reminders` - Full-page reminders management view
  - `/dashboard/posts/:id` - Post detail page with reminder creation
- **Note:** Reminders can ONLY be created from the PostDetail page or the Reminders page, NOT from PostCard dropdown menu

### Frontend Architecture

**Files:**
- `contexts/AuthContext.tsx` - Global auth state, auto token refresh
- `lib/api.ts` - Axios with JWT interceptors, race condition prevention
- `lib/auth.ts` - Token management utilities

**Routing:**
- `/` - Public landing page
- `/auth/callback` - OAuth callback handler
- `/dashboard` - Protected: Main dashboard with posts grid/list
- `/dashboard/posts/:id` - Protected: Post detail page
- `/reminders` - Protected: Reminders management page

**Hooks:**
- **Posts:** `usePosts`, `usePost`, `useImportPosts`, `useImportStatus`, `useUpdatePostNotes`, `useDeletePost`
- **Tags:** `useTags`, `useCreateTag`, `useUpdateTag`, `useDeleteTag`, `usePostTags`, `useAddTagsToPost`, `useRemoveTagFromPost`
- **Reminders:** `useReminders`, `usePostReminders`, `useCreateReminder`, `useUpdateReminder`, `useDeleteReminder`, `useMarkReminderRead`, `useUnreadCount`, `useHasReminders`
- **Subscriptions:** `useSubscription`, `useUsage`
- **Notifications:** `useNotifications` (triggered reminders)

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

Reminders (25+ tests - pending implementation):
- `test_models.py` - Reminder model, status tracking, methods (5 tests)
- `test_api.py` - CRUD endpoints, subscription limits, filters (12 tests)
- `test_tasks.py` - Task scheduling, triggering, email sending (8+ tests)

**Run Tests:**
```bash
python -m pytest                    # All tests (227+ tests when reminders tests added)
python -m pytest -v                 # Verbose
python -m pytest -k "test_name"     # Specific test
python -m pytest reminders/         # Only reminders tests (25+ tests)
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

### Creating and Managing Reminders

**Creating a reminder with precise task scheduling:**
```python
from reminders.tasks import schedule_reminder
from reminders.serializers import ReminderSerializer
from subscriptions.decorators import require_reminders_limit

class ReminderListCreateView(APIView):
    @require_reminders_limit
    def post(self, request):
        """Create reminder and schedule exact-time task"""
        serializer = ReminderSerializer(data=request.data, context={"request": request})

        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        # Save reminder
        reminder = serializer.save(user=request.user)

        # Increment subscription count
        request.user.subscription.increment_reminders_count()

        # Schedule Celery task for exact trigger time
        task_id = schedule_reminder(reminder)

        logger.info(
            f"Scheduled reminder {reminder.id} for {reminder.reminder_date}",
            extra={"user_id": request.user.id, "task_id": task_id}
        )

        return Response(ReminderDetailSerializer(reminder).data, status=201)
```

**Updating a reminder (reschedules task if date changed):**
```python
from reminders.tasks import schedule_reminder, revoke_reminder_task

def patch(self, request, reminder_id):
    """Update reminder and reschedule if needed"""
    reminder = Reminder.objects.get(id=reminder_id, user=request.user)

    # Store old date to detect changes
    old_date = reminder.reminder_date
    new_date = request.data.get("reminder_date")

    # Update reminder
    serializer = ReminderSerializer(reminder, data=request.data, partial=True)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)

    updated_reminder = serializer.save()

    # If date changed, reschedule task
    if new_date and str(old_date) != str(new_date):
        # Cancel old scheduled task
        revoke_reminder_task(reminder)

        # Reset triggered status if needed
        if updated_reminder.is_triggered:
            updated_reminder.is_triggered = False
            updated_reminder.triggered_at = None
            updated_reminder.save(update_fields=["is_triggered", "triggered_at"])

        # Schedule new task with updated date
        schedule_reminder(updated_reminder)

    return Response(ReminderDetailSerializer(updated_reminder).data)
```

**Deleting a reminder (revokes scheduled task):**
```python
def delete(self, request, reminder_id):
    """Delete reminder and cancel scheduled task"""
    reminder = Reminder.objects.get(id=reminder_id, user=request.user)

    # Revoke scheduled Celery task before deleting
    revoke_reminder_task(reminder)

    # Delete reminder
    reminder.delete()

    # Decrement subscription count
    request.user.subscription.decrement_reminders_count()

    return Response(status=204)
```

**Triggering reminders (Celery task):**
```python
from celery import shared_task
from reminders.models import Reminder

@shared_task(bind=True, max_retries=3)
def trigger_single_reminder(self, reminder_id):
    """
    Triggered automatically at reminder_date via apply_async(eta=...).
    This provides precise timing instead of periodic checks.
    """
    try:
        reminder = Reminder.objects.select_related("user", "post").get(id=reminder_id)

        # Skip if already triggered
        if reminder.is_triggered:
            return

        # Mark as triggered
        reminder.mark_as_triggered()

        # Send email if user has email notifications enabled
        if reminder.user.notification_email and reminder.user.email_notifications_enabled:
            send_reminder_email.delay(reminder_id)

        logger.info(f"Triggered reminder {reminder_id} for user {reminder.user.id}")

    except Reminder.DoesNotExist:
        logger.warning(f"Reminder {reminder_id} not found (may have been deleted)")
    except Exception as e:
        logger.error(f"Error triggering reminder: {str(e)}", exc_info=True)
        # Retry with exponential backoff
        raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))
```

**Querying reminders efficiently:**
```python
# Get unread triggered reminders for notification badge
unread_count = Reminder.objects.filter(
    user=request.user,
    is_triggered=True,
    is_read=False
).count()

# Get upcoming reminders with post details
upcoming = Reminder.objects.filter(
    user=request.user,
    is_triggered=False
).select_related("user", "post").order_by("reminder_date")[:10]

# Get all reminders for a specific post
post_reminders = Reminder.objects.filter(
    user=request.user,
    post_id=post_id
).order_by("-reminder_date")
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

### Using Reminders Hooks in Frontend

**Fetching reminders with filters:**
```typescript
import { useReminders } from '@/hooks/useReminders';

const RemindersPage = () => {
  const [filter, setFilter] = useState<'upcoming' | 'triggered' | 'all'>('upcoming');
  const { data, isLoading, error } = useReminders(filter, 100, 0);

  const reminders = data?.results || [];

  if (isLoading) return <div>Loading reminders...</div>;
  if (error) return <div>Error: {error.message}</div>;

  return (
    <div>
      {reminders.map(reminder => (
        <ReminderCard key={reminder.id} reminder={reminder} />
      ))}
    </div>
  );
};
```

**Getting reminders for a specific post:**
```typescript
import { usePostReminders } from '@/hooks/useReminders';

const PostDetail = ({ postId }: { postId: number }) => {
  const { data: reminders = [], isLoading } = usePostReminders(postId);

  const upcomingReminder = reminders.find(r => !r.is_triggered);

  return (
    <div>
      {upcomingReminder && (
        <ReminderBadge reminderDate={upcomingReminder.reminder_date} />
      )}
    </div>
  );
};
```

**Creating a reminder:**
```typescript
import { useCreateReminder } from '@/hooks/useReminders';
import { toast } from 'sonner';

const CreateReminderButton = ({ postId }: { postId: number }) => {
  const createReminder = useCreateReminder();

  const handleCreate = () => {
    createReminder.mutate(
      {
        post: postId,
        reminder_date: new Date('2025-12-31T10:00:00'),
        message: 'Check this post again',
      },
      {
        onSuccess: () => {
          toast.success('Reminder created successfully!');
        },
        onError: (error) => {
          toast.error('Failed to create reminder');
        },
      }
    );
  };

  return (
    <button onClick={handleCreate} disabled={createReminder.isPending}>
      Set Reminder
    </button>
  );
};
```

**Deleting a reminder:**
```typescript
import { useDeleteReminder } from '@/hooks/useReminders';
import { toast } from 'sonner';

const DeleteReminderButton = ({ reminderId }: { reminderId: number }) => {
  const deleteReminder = useDeleteReminder();

  const handleDelete = () => {
    deleteReminder.mutate(reminderId, {
      onSuccess: () => {
        toast.success('Reminder deleted');
      },
    });
  };

  return (
    <button onClick={handleDelete} disabled={deleteReminder.isPending}>
      Delete
    </button>
  );
};
```

**Showing unread notification count:**
```typescript
import { useUnreadCount } from '@/hooks/useReminders';

const NotificationBell = () => {
  const { data: unreadCount = 0 } = useUnreadCount();

  return (
    <button>
      <Bell />
      {unreadCount > 0 && <Badge>{unreadCount}</Badge>}
    </button>
  );
};
```

## Environment Variables

### Backend (.env)
```
# Django
SECRET_KEY=<django_secret_key>
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:8080

# Reddit OAuth
REDDIT_CLIENT_ID=<your_client_id>
REDDIT_CLIENT_SECRET=<your_client_secret>
REDDIT_REDIRECT_URI=http://127.0.0.1:8000/api/auth/reddit/callback/

# Frontend
FRONTEND_URL=http://localhost:8080

# Email (for reminders - development uses console backend)
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
DEFAULT_FROM_EMAIL=Savvitic <noreply@savvitic.com>

# Celery & Redis (for background tasks and reminders)
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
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
7. **Don't** forget to revoke Celery tasks when updating/deleting reminders - causes duplicate triggers
8. **Don't** use periodic checks for time-sensitive tasks - use `apply_async(eta=...)` for precise timing
9. **Don't** forget to increment/decrement subscription counts when creating/deleting reminders
10. **Don't** send emails without checking `email_notifications_enabled` flag
11. **Don't** add "Add Reminder" to PostCard dropdown menu - reminders should only be created from PostDetail page or Reminders page to avoid nested dialogs and maintain clean UX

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