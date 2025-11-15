# CLAUDE.md

This file provides guidance to Claude Code when working with this repository.

## Project Context

**Savvitic is a production SaaS application preparing for launch.** Write enterprise-grade code with focus on security, scalability, and maintainability.

**Product:** Search engine for Reddit saved posts with tagging, categorization, and reminders.

**Tech Stack:**
- Backend: Django 5.2.7 + DRF + JWT (SimpleJWT) + Celery + Redis
- Frontend: React 18 + TypeScript + Vite + shadcn/ui
- Auth: Reddit OAuth 2.0 + **Mandatory Email Verification**
- DB: SQLite (dev), PostgreSQL (prod)
- Payments: DodoPayments for subscription billing
- Subscriptions: FREE (100 posts, 1 reminder) / PREMIUM (unlimited)

## Critical Architecture Changes (Dec 2024)

### ⚠️ Email System Redesign
**Single Email Field:** The system was redesigned to use a **single mandatory email field** instead of optional progressive profiling.

**Key Changes:**
- **REMOVED:** `notification_email` field (deprecated)
- **NOW USE:** `email` field (Django's built-in User.email)
- **New Fields:** `email_collection_completed`, `is_onboarding_complete`
- **Email Required:** All users must provide and verify email after Reddit OAuth

**Authentication Flow:**
1. User clicks "Connect Reddit" → Reddit OAuth
2. Backend creates user with empty email → Redirects to `/email-collection` with JWT tokens
3. User provides email (mandatory, no skip) → Verification email sent
4. User verifies email → Full access unlocked (import posts, premium upgrade, reminders)

**Email Verification Security (Production-Ready):**
- **Permission Class:** `IsEmailVerified` (in `authentication.permissions.py`)
- **Usage:** Add to `permission_classes = [IsAuthenticated, IsEmailVerified]` for protected endpoints
- **Protected Endpoints:**
  - `/api/posts/import/` - Import Reddit saved posts
  - `/api/subscriptions/create-checkout/` - Upgrade to Premium
  - `/api/subscriptions/cancel/` - Cancel subscription
  - `/api/reminders/` (POST) - Create reminders
  - `/api/reminders/{id}/` (PATCH, DELETE) - Update/delete reminders
  - `/api/reminders/{id}/mark-read/` - Mark reminders as read
- **Error Response:** `{"error": "Email verification required...", "code": "EMAIL_VERIFICATION_REQUIRED"}` (403)
- **Frontend Handling:** Shows verification prompt with link to Settings page

## Code Standards

### Non-Negotiable Rules

1. **Security First**
   - Never expose secrets in code/logs
   - Validate ALL user inputs (SQL injection, XSS, CSRF)
   - Use parameterized queries only
   - Environment variables for config
   - **Email Verification Required:** ALWAYS add `IsEmailVerified` to permission_classes for endpoints that handle user data or premium features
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

## Development Commands

### Backend
```bash
cd backend
python manage.py runserver          # Dev server (http://127.0.0.1:8000)
python manage.py makemigrations     # Create migrations
python manage.py migrate            # Apply migrations
python -m pytest                    # Run all tests (307 tests)
ruff check . && ruff format .       # Lint and format

# Celery (for background tasks and reminders)
celery -A config worker -l info     # Start Celery worker
celery -A config beat -l info       # Start Celery Beat (scheduled tasks)
```

### Frontend
```bash
cd frontend
npm run dev                         # Dev server (http://localhost:8080)
npm run build                       # Production build
npm run lint                        # Lint code
```

## Key Architecture

### Custom User Model (`authentication/models.py`)

**Email Fields:**
- `email` - **Primary email** for account, billing, and notifications (mandatory)
- `email_verified` - Boolean, must be True for premium features
- `email_collection_completed` - Boolean, set after email provided
- `email_notifications_enabled` - Boolean, toggle email reminders

**Reddit OAuth Fields:**
- `reddit_id`, `reddit_access_token`, `reddit_refresh_token`, `reddit_token_expires_at`

**Properties:**
- `has_reddit_auth`, `is_reddit_token_expired`, `needs_reddit_token_refresh`
- `is_onboarding_complete` - True if email collected AND verified

**Methods:** `refresh_reddit_token()`, `generate_verification_token()`

### Subscription System (`subscriptions/models.py`)

**UserSubscription Model:**
- Auto-created via signal when User is created
- Tiers: FREE (100 posts, 1 reminder) / PREMIUM (unlimited)
- Methods: `can_import_more_posts()`, `can_create_reminder()`, `upgrade_to_premium()`
- DodoPayments fields: `dodo_customer_id`, `dodo_subscription_id`, `subscription_status`

**DodoPayments Integration (`subscriptions/dodo_client.py`):**
- **Requires verified email** before creating customer
- No placeholder emails allowed
- Uses `user.email` directly for billing

### Reminders System (`reminders/models.py`)

**Hybrid Notification System:**
- **Primary:** In-app notifications (always shown)
- **Secondary:** Email notifications (optional, requires verified email)

**Task Scheduling:**
- Individual task scheduling via `apply_async(eta=reminder_date)` for precise timing
- Each reminder schedules its own Celery task
- Fallback: 15-minute periodic check for missed reminders (safety net only)

**Email Sending:**
- Uses `user.email` field (not `notification_email`)
- Checks `email_verified` and `email_notifications_enabled` before sending

## Testing

### Test Fixtures (`conftest.py`)
All user fixtures now include verified emails by default:
- `user` - Basic user with verified email
- `user_with_reddit` - User with Reddit auth + verified email
- `user_with_expired_reddit_token` - User with expired Reddit token + verified email

**Important:** All users have auto-created subscriptions via signal. Use `user.subscription` to access.

### Run Tests
```bash
python -m pytest                    # All tests (280+ tests)
python -m pytest authentication/    # Auth tests (51 tests)
python -m pytest subscriptions/     # Subscription tests (41 tests)
python -m pytest reminders/         # Reminders tests (53 tests)
python -m pytest posts/             # Posts tests (63 tests)
python -m pytest tags/              # Tags tests (47 tests)
```

## Common Patterns

### Email Collection (New User Onboarding)
```python
# Backend: After Reddit OAuth, redirect new users to email collection
if not user.email_collection_completed or not user.email:
    redirect_path = "/email-collection"
else:
    redirect_path = "/auth/callback"
```

### Email Verification Checks
```python
# Check if user can access premium features
if not user.email_verified:
    raise PermissionDenied("Email verification required")

# Middleware blocks these endpoints for unverified users:
# - /api/posts/import/
# - /api/subscriptions/create-checkout/
# - /api/subscriptions/cancel/
```

### DodoPayments Customer Creation
```python
# Requires verified email (no placeholders)
if not user.email or not user.email_verified:
    raise ValueError("User email must be verified")

customer = client.create_customer(user)  # Uses user.email
```

### Sending Reminder Emails
```python
# Use user.email (not notification_email)
if user.email and user.email_verified and user.email_notifications_enabled:
    send_reminder_email.delay(reminder_id)
```

## API Endpoints

### Authentication
- `GET /api/auth/reddit/login/` - Initiate Reddit OAuth
- `GET /api/auth/reddit/callback/` - OAuth callback
- `POST /api/auth/complete-email-setup/` - **NEW: Mandatory email collection**
- `POST /api/auth/send-verification-email/` - Resend verification email
- `GET /api/auth/verify-email/<token>/` - Verify email via link
- `GET /api/auth/profile/` - Get user profile
- `POST /api/auth/logout/` - Logout and blacklist tokens

### Subscriptions
- `GET /api/subscriptions/usage/` - Current usage stats
- `POST /api/subscriptions/create-checkout/` - Create DodoPayments checkout (requires verified email)
- `POST /api/subscriptions/webhook/` - DodoPayments webhook handler
- `POST /api/subscriptions/cancel/` - Cancel subscription (requires verified email)

### Reminders
- `GET /api/reminders/` - List reminders (filters: upcoming/triggered/all)
- `POST /api/reminders/` - Create reminder (checks subscription limit, schedules task)
- `PATCH /api/reminders/{id}/` - Update reminder (reschedules task if date changed)
- `DELETE /api/reminders/{id}/` - Delete reminder (revokes scheduled task)
- `POST /api/reminders/{id}/mark-read/` - Mark as read
- `GET /api/reminders/unread-count/` - Unread triggered reminders count

## Environment Variables

### Backend (.env)
```
SECRET_KEY=<django_secret_key>
DEBUG=True
FRONTEND_URL=http://localhost:8080

# Reddit OAuth
REDDIT_CLIENT_ID=<your_client_id>
REDDIT_CLIENT_SECRET=<your_client_secret>
REDDIT_REDIRECT_URI=http://127.0.0.1:8000/api/auth/reddit/callback/

# DodoPayments
DODO_API_KEY=<dodo_api_key>
DODO_WEBHOOK_SECRET=<dodo_webhook_secret>
DODO_ENVIRONMENT=test_mode
DODO_PREMIUM_PLAN_ID=<dodo_plan_id>

# Email (development uses console backend)
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
DEFAULT_FROM_EMAIL=Savvitic <noreply@savvitic.com>
EMAIL_VERIFICATION_EXPIRY_HOURS=24

# Celery & Redis
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

### Frontend (.env)
```
VITE_API_URL=http://localhost:8000/api
```

## Frontend Components

### Email Flow Components
- `EmailCollection.tsx` - **NEW:** Mandatory email collection page after OAuth
- `EmailVerificationBanner.tsx` - **NEW:** Persistent banner for unverified users
- `EmailVerificationHandler.tsx` - Handles email verification link clicks
- `EmailVerificationSuccess.tsx` - Success page after verification
- `EmailVerificationError.tsx` - Error page for invalid/expired tokens

### Protected Routes
All routes under `<ProtectedRoute>` require authentication. Email verification is checked by backend middleware for sensitive operations.

## Documentation

- `docs/TODOS.md` - Step-by-step MVP implementation checklist with 280+ tests
- Base settings: `config/settings/base.py`
- Dev settings: `config/settings/development.py`
- Prod settings: `config/settings/production.py`

## Production Checklist

**Before Deploying:**
- [ ] No `print()` or `console.log` (use logging)
- [ ] All error responses have error codes
- [ ] Tests written and passing (280+ tests)
- [ ] User inputs validated
- [ ] No secrets in code
- [ ] Database queries optimized with select_related/prefetch_related
- [ ] Pagination implemented
- [ ] Email verification enforced
- [ ] DodoPayments webhook configured with proper signature verification
