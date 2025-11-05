# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Context

**Savvitic is a production SaaS application preparing for launch.** All code must meet enterprise-grade standards with a focus on security, scalability, reliability, and maintainability. Write code as a senior software engineer building a real business with paying customers.

### Product Overview

Savvitic is a search engine for Reddit saved posts. It allows users to organize, search, and resurface their saved content through a clean dashboard with tagging, categorization, and reminder features.

**Tech Stack:**
- **Backend:** Django 5.2.7 with Django REST Framework
- **Frontend:** React 18 + TypeScript + Vite + shadcn/ui (Radix UI components)
- **Authentication:** Reddit OAuth 2.0 with JWT tokens (SimpleJWT)
- **Database:** SQLite (development), PostgreSQL (production)
- **State Management:** React Query (TanStack Query) + Context API

## Production-Grade Code Standards

### Code Quality Principles

**All code must adhere to these non-negotiable standards:**

1. **Security First**
   - Never expose sensitive data (API keys, tokens, secrets) in code or logs
   - Validate and sanitize ALL user inputs (SQL injection, XSS, CSRF protection)
   - Use parameterized queries, never string concatenation for database operations
   - Implement rate limiting on authentication endpoints and API routes
   - Follow OWASP Top 10 security best practices
   - Use environment variables for all configuration (12-factor app methodology)
   - Implement proper CORS configuration (no wildcard origins in production)

2. **Error Handling & Resilience**
   - Never use bare `try/except` blocks - always catch specific exceptions
   - Log errors with appropriate context (user ID, request ID, timestamp)
   - Return meaningful error messages to users (avoid stack traces in production)
   - Implement graceful degradation for external service failures (Reddit API)
   - Use database transactions for multi-step operations
   - Add retry logic with exponential backoff for external API calls
   - Handle edge cases: null values, empty arrays, missing fields

3. **Performance & Scalability**
   - Use database indexes on frequently queried fields (reddit_id, created_at)
   - Implement pagination for all list endpoints (never return unbounded data)
   - Use `select_related` and `prefetch_related` to avoid N+1 queries
   - Cache expensive operations (Reddit API responses, user profiles)
   - Optimize frontend bundle size (code splitting, lazy loading)
   - Use React Query for data caching and background refetching
   - Compress API responses (gzip)

4. **Type Safety & Documentation**
   - Use TypeScript strictly (enable `strict: true` before production)
   - Add JSDoc/docstrings for all public functions and classes
   - Define clear interface contracts between frontend and backend (TypeScript types)
   - Use Django type hints (Python 3.10+)
   - Document API endpoints with drf-spectacular (OpenAPI/Swagger)
   - Add inline comments for complex business logic

5. **Testing & Quality Assurance**
   - Write unit tests for business logic (models, utilities, helpers)
   - Add integration tests for API endpoints
   - Test authentication flows end-to-end
   - Validate error handling paths (what happens when Reddit API is down?)
   - Test edge cases: expired tokens, invalid inputs, race conditions
   - Use factories/fixtures for test data (avoid hardcoded values)

6. **Code Organization & Maintainability**
   - Follow DRY (Don't Repeat Yourself) - extract reusable utilities
   - Single Responsibility Principle - functions/classes do one thing well
   - Keep functions small (< 50 lines) and focused
   - Use meaningful variable names (avoid `data`, `temp`, `x`)
   - Organize imports: standard library → third-party → local
   - Remove dead code and commented-out code before committing
   - Use consistent naming conventions (snake_case for Python, camelCase for TypeScript)

7. **Logging & Monitoring**
   - Use `logging` module (never `print()` statements)
   - Log critical operations: authentication, OAuth callbacks, token refreshes
   - Use appropriate log levels: INFO (success), WARNING (expected failures), ERROR (unexpected failures)
   - Include context in logs: `extra={'user_id': user.id}` but never log sensitive data
   - Use `exc_info=True` for exception logging

8. **Database & Data Integrity**
   - Use database constraints (unique, not null, foreign keys)
   - Add database migrations for schema changes (never manual SQL)
   - Include data migrations when changing model structure
   - Use atomic transactions for operations affecting multiple tables
   - Soft delete important records (add `is_deleted` flag instead of hard delete)
   - Add `created_at` and `updated_at` timestamps to all models

## Development Commands

### Backend
```bash
cd backend
python manage.py runserver          # Start dev server (http://127.0.0.1:8000)
python manage.py makemigrations     # Create migrations
python manage.py migrate            # Apply migrations
python -m pytest                    # Run all tests
python -m pytest authentication/    # Run specific app tests
ruff check . && ruff format .       # Lint and format
```

### Frontend
```bash
cd frontend
npm run dev                         # Start dev server (http://localhost:8080)
npm run build                       # Production build
npm run lint                        # Lint code
```

## Architecture & Key Patterns

### Backend Architecture

**Settings Structure:**
- `backend/config/settings/base.py` - Shared settings for all environments
- `backend/config/settings/development.py` - Development-specific settings (DEBUG=True, SQLite)
- `backend/config/settings/production.py` - Production settings
- Settings are selected via `DJANGO_SETTINGS_MODULE` environment variable (defaults to `config.settings.development`)

**Authentication Flow:**
1. User clicks "Connect Reddit" → Frontend calls `/api/auth/reddit/login/`
2. Backend generates OAuth state (stored in `OAuthState` model for CSRF protection), returns Reddit OAuth URL
3. User redirects to Reddit, authorizes app
4. Reddit redirects to `/api/auth/reddit/callback/` with code + state
5. Backend validates state, exchanges code for Reddit tokens, fetches user profile
6. Backend creates/updates `User` model with Reddit tokens, generates JWT tokens
7. Backend redirects to frontend with JWT tokens in URL params
8. Frontend stores tokens in localStorage, fetches user profile

**Custom User Model:**
- Located at `backend/authentication/models.py`
- Extends `AbstractUser` with Reddit OAuth fields:
  - `reddit_id` - Reddit user ID (unique identifier)
  - `reddit_access_token` - Reddit OAuth access token
  - `reddit_refresh_token` - Reddit OAuth refresh token
  - `reddit_token_expires_at` - Token expiration timestamp
- Properties:
  - `has_reddit_auth` - Check if user has valid Reddit tokens
  - `is_reddit_token_expired` - Check if Reddit token is expired
  - `needs_reddit_token_refresh` - Check if token needs refresh (5-min buffer)
- Methods:
  - `refresh_reddit_token()` - Refresh Reddit access token, returns new token data

**API Authentication:**
- Uses `rest_framework_simplejwt.authentication.JWTAuthentication`
- Access token lifetime: 60 minutes
- Refresh token lifetime: 7 days
- Tokens are rotated on refresh and old tokens are blacklisted

### Frontend Architecture

**Routing Structure:**
- Landing page: `/` (public)
- Auth callback: `/auth/callback` (public, handles OAuth redirect)
- Dashboard: `/dashboard` (protected route)
- Protected routes use `<ProtectedRoute />` component which checks authentication status

**Authentication Context:**
- `frontend/src/contexts/AuthContext.tsx` provides global auth state
- Stores user object, loading state, and auth methods
- Automatically fetches user profile on app mount if tokens exist
- `useAuth()` hook for accessing auth state in components

**API Client:**
- `frontend/src/lib/api.ts` - Axios instance with interceptors
- Request interceptor: Automatically adds JWT token to `Authorization` header
- Response interceptor: Handles 401 errors by refreshing tokens, then retrying original request
- Base URL configurable via `VITE_API_URL` env variable (defaults to `http://localhost:8000/api`)

**Component Library:**
- Uses shadcn/ui components (Radix UI primitives + Tailwind CSS)
- Components located in `frontend/src/components/ui/`
- Custom components in `frontend/src/components/`
- Path alias: `@/*` maps to `frontend/src/*`

**State Management:**
- React Query (TanStack Query) for server state
- Context API for global client state (auth, theme)
- Query client configured with 5-minute stale time, disabled window focus refetch

## Environment Variables

**Backend (`backend/.env`):**
```
REDDIT_CLIENT_ID=<your_reddit_client_id>
REDDIT_CLIENT_SECRET=<your_reddit_client_secret>
REDDIT_REDIRECT_URI=http://127.0.0.1:8000/api/auth/reddit/callback/
FRONTEND_URL=http://localhost:8080
SECRET_KEY=<django_secret_key>
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:8080
```

**Frontend (`frontend/.env`):**
```
VITE_API_URL=http://localhost:8000/api
```

## Important Implementation Details

### Reddit OAuth Scopes
The app requests these Reddit API scopes:
- `identity` - Access to user's basic profile
- `history` - Access to user's browsing history
- `read` - Read access to posts/comments
- `save` - Access to saved posts

### OAuth State Management
- `OAuthState` model stores temporary state tokens (10-minute expiration)
- States are single-use and marked as `used=True` after validation
- Expired states are cleaned up automatically before creating new ones
- This prevents CSRF attacks during OAuth flow

### Token Refresh Flow

**See `TOKEN_MANAGEMENT.md` for comprehensive documentation.**

**JWT Tokens (App Authentication):**
- Frontend automatically refreshes expired access tokens using refresh token
- Race condition prevention: Only one refresh request at a time, other requests queue and wait
- If refresh fails, user is logged out and redirected to home page
- Backend uses rotating refresh tokens - new refresh token issued on each refresh
- Old refresh tokens are blacklisted after rotation

**Reddit Tokens (Reddit API Access):**
- Proactive refresh: Tokens refreshed 5 minutes before expiration
- User model provides: `needs_reddit_token_refresh`, `is_reddit_token_expired`, `refresh_reddit_token()`
- Utility mixin/decorator available for views: `EnsureRedditTokenMixin` and `@ensure_reddit_token`
- API endpoints: `/api/auth/reddit/refresh/` (manual), `/api/auth/reddit/status/` (auto-refresh)
- When building Reddit API features, use utilities from `backend/authentication/utils.py`

### CORS Configuration
- Backend allows credentials (`CORS_ALLOW_CREDENTIALS = True`)
- Frontend sends credentials with requests (`withCredentials: true` in axios)
- Allowed origins configurable via environment variable

## Code Style & Conventions

### Backend (Python/Django)

**Linting & Formatting:**
- Use `ruff check .` before every commit
- Use `ruff format .` to auto-format code
- Configured to ignore F403 (star imports) and F405 (undefined from star imports) only for settings modules
- All other code should follow strict PEP 8 standards

**Django Best Practices:**
- Use Django's ORM exclusively (no raw SQL unless absolutely necessary)
- Implement custom managers for complex querysets (avoid business logic in views)
- Use Django signals sparingly (explicit is better than implicit)
- Prefer class-based views with mixins for reusable logic
- Use Django's built-in validators and form validation
- Implement custom permissions classes for complex authorization logic
- Use `@transaction.atomic` decorator for operations affecting multiple models

**API Design:**
- Follow REST principles (proper HTTP methods: GET, POST, PUT, PATCH, DELETE)
- Use appropriate HTTP status codes (200, 201, 204, 400, 401, 403, 404, 500)
- Return consistent error response format: `{"error": "message", "code": "ERROR_CODE"}`
- Version your API endpoints (`/api/v1/...`) for future compatibility
- Use serializers for all input validation and output formatting
- Implement pagination using DRF's built-in pagination classes
- Add `@extend_schema` decorators for all API views (drf-spectacular)

### Frontend (TypeScript/React)

**Linting & Formatting:**
- Run `npm run lint` before every commit
- Fix all ESLint errors (warnings are acceptable only temporarily)
- Use Prettier for consistent code formatting (integrate with VSCode)
- **TODO: Enable strict TypeScript before production** (`strict: true`, `noImplicitAny: true`)

**React Best Practices:**
- Use functional components with hooks (no class components)
- Extract custom hooks for reusable stateful logic
- Memoize expensive computations with `useMemo`
- Memoize callbacks passed to child components with `useCallback`
- Use React Query for all server state (no useState for API data)
- Implement proper loading and error states for all async operations
- Use Suspense and lazy loading for code splitting
- Avoid prop drilling - use Context API or React Query for global state

**Component Organization:**
- Place reusable UI components in `components/ui/`
- Place feature-specific components in `components/[feature]/`
- Create custom hooks in `hooks/`
- Keep page components in `pages/`
- Extract API calls to `lib/api/` (separate files per domain: `auth.ts`, `posts.ts`)

**State Management:**
- Use React Query for server state (fetching, caching, synchronizing)
- Use Context API for client state (theme, user preferences)
- Keep component state local when possible
- Use URL parameters for shareable state (filters, pagination)

**Accessibility (a11y):**
- Add proper ARIA labels to interactive elements
- Ensure keyboard navigation works for all features
- Use semantic HTML elements (`<button>`, `<nav>`, `<main>`)
- Maintain color contrast ratios (WCAG AA standard)
- Test with screen readers before major releases

## Production Readiness Checklist

**Code Quality:**
- [ ] No `print()` or `console.log` (use proper logging)
- [ ] All error responses include structured error codes
- [ ] Functions have docstrings/JSDoc comments

**Security:**
- [ ] User inputs validated and sanitized
- [ ] Secrets in environment variables (never in code)
- [ ] No sensitive data in logs

**Testing:**
- [ ] Tests written for new features
- [ ] All tests passing (`pytest`)
- [ ] Edge cases covered (null values, expired tokens, API failures)

**Performance:**
- [ ] Database queries optimized (avoid N+1 queries)
- [ ] Pagination implemented for list endpoints

## Authentication & Security Patterns

### When Building Features That Access Reddit API

**Always use the token refresh utilities:**
```python
# In Django views
from authentication.utils import EnsureRedditTokenMixin

class MyRedditView(EnsureRedditTokenMixin, APIView):
    def get(self, request):
        # Token is guaranteed fresh here
        reddit_token = request.user.reddit_access_token
        # Call Reddit API...
```

**Or use the decorator:**
```python
from authentication.utils import ensure_reddit_token

@ensure_reddit_token
def my_view(request):
    # Token is guaranteed fresh here
    pass
```

### When Building New API Endpoints

**Template for production-ready view:**
```python
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema
import logging

logger = logging.getLogger(__name__)

class MyEndpoint(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Brief description",
        description="Detailed description",
        responses={200: MySerializer, 400: ErrorSerializer}
    )
    def get(self, request):
        try:
            # 1. Validate inputs
            # 2. Business logic
            # 3. Return response

            logger.info(f"User {request.user.id} performed action")
            return Response(data, status=status.HTTP_200_OK)

        except SpecificException as e:
            logger.error(f"Error in MyEndpoint: {str(e)}", extra={
                'user_id': request.user.id,
                'request_id': request.META.get('HTTP_X_REQUEST_ID')
            })
            return Response(
                {'error': 'User-friendly message', 'code': 'ERROR_CODE'},
                status=status.HTTP_400_BAD_REQUEST
            )
```

### When Building Frontend Components

**Template for production-ready component:**
```typescript
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { api } from '@/lib/api';

interface MyComponentProps {
  userId: string;
}

/**
 * MyComponent - Brief description
 *
 * @param userId - The user ID to fetch data for
 */
export const MyComponent = ({ userId }: MyComponentProps) => {
  // 1. State and hooks
  const [localState, setLocalState] = useState<string>('');

  // 2. Data fetching with React Query
  const { data, isLoading, error } = useQuery({
    queryKey: ['myData', userId],
    queryFn: async () => {
      const response = await api.get(`/endpoint/${userId}`);
      return response.data;
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  // 3. Early returns for loading/error states
  if (isLoading) {
    return <div>Loading...</div>;
  }

  if (error) {
    return <div>Error loading data. Please try again.</div>;
  }

  // 4. Main render
  return (
    <div>
      {/* Component content */}
    </div>
  );
};
```

## Common Pitfalls to Avoid

1. **Don't expose user data across tenants** - Always filter by `request.user` in backend queries
2. **Don't trust frontend validation** - Always validate on backend
3. **Don't use `.get()` without try/except** - Use `.filter().first()` or handle DoesNotExist
4. **Don't make API calls in loops** - Batch requests or use database joins
5. **Don't store tokens in URLs** - Redirect immediately and store in localStorage (frontend) or secure cookies
6. **Don't ignore database migrations** - Always create migrations after model changes
7. **Don't hardcode Reddit API limits** - Reddit has rate limits (60 requests/minute), implement exponential backoff
8. **Don't block the main thread** - Use async operations for I/O (database, API calls)

## Testing

### Backend Testing (pytest + pytest-django)

**Test Stack:**
- `pytest` - Testing framework
- `pytest-django` - Django integration for pytest
- `pytest-mock` - Mocking for API calls
- `freezegun` - Time manipulation for date/time testing

**Test Structure:**
```
backend/
├── conftest.py                          # Shared fixtures
├── pytest.ini                           # Pytest configuration
└── authentication/
    ├── test_authentication.py           # JWT auth, logout, token blacklisting
    ├── test_reddit_oauth.py             # OAuth flow, CSRF protection
    └── test_reddit_token_refresh.py     # Token refresh logic
```

**Common Fixtures (conftest.py):**
- `api_client` - Unauthenticated API client
- `user` - Basic user without Reddit auth
- `user_with_reddit` - User with Reddit tokens
- `authenticated_client` - API client with JWT auth
- `mock_reddit_api` - Mocked Reddit API responses

**Writing Tests:**
```python
import pytest

@pytest.mark.django_db
class TestMyFeature:
    def test_something(self, authenticated_client, user):
        """Test description"""
        response = authenticated_client.get('/api/endpoint/')
        assert response.status_code == 200

    def test_with_mock(self, mocker):
        """Test with mocked external API"""
        mock_response = mocker.Mock()
        mock_response.json.return_value = {'data': 'test'}
        mocker.patch('requests.get', return_value=mock_response)
```

**Running Tests:**
```bash
cd backend
python -m pytest                    # Run all tests
python -m pytest authentication/    # Run app tests
python -m pytest -v                 # Verbose output
python -m pytest -k "test_name"     # Run specific test
```

**Coverage:** 51 tests covering authentication flows, OAuth security, token management

### Frontend Testing

**TODO: Set up Jest + React Testing Library**

## Production Deployment Considerations

1. **Environment Variables** - Use `.env.production` with real values
2. **Database** - Migrate from SQLite to PostgreSQL
3. **Static Files** - Configure WhiteNoise or CDN for serving static assets
4. **HTTPS** - Enforce HTTPS in production (SECURE_SSL_REDIRECT=True)
5. **Session Security** - Set SESSION_COOKIE_SECURE=True, CSRF_COOKIE_SECURE=True
6. **Error Tracking** - Configure Sentry or similar service
7. **Monitoring** - Set up health check endpoint (`/api/health/`)
8. **Backups** - Automated database backups (daily minimum)
9. **Rate Limiting** - Configure Django RateLimiting or use Nginx
10. **Caching** - Set up Redis for session storage and caching

## Notes

- Use context7 to check up-to-date docs when needed for implementing new libraries or frameworks
- All authentication code is fully tested (51 tests) - check `backend/authentication/test_*.py` for examples
- When adding new features, write tests following the existing patterns in `conftest.py`