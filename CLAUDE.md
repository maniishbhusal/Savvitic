# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Savvitic is a search engine for Reddit saved posts. It allows users to organize, search, and resurface their saved content through a clean dashboard with tagging, categorization, and reminder features.

**Tech Stack:**
- **Backend:** Django 5.2.7 with Django REST Framework
- **Frontend:** React 18 + TypeScript + Vite + shadcn/ui (Radix UI components)
- **Authentication:** Reddit OAuth 2.0 with JWT tokens (SimpleJWT)
- **Database:** SQLite (development), configurable for production
- **State Management:** React Query (TanStack Query) + Context API

## Development Commands

### Backend (Django)

```bash
cd backend

# Environment setup
python -m venv .venv
# Activate: .venv\Scripts\activate (Windows) or source .venv/bin/activate (Unix)
pip install -r requirements.txt

# Development server (default: http://127.0.0.1:8000)
python manage.py runserver

# Database migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser for admin panel
python manage.py createsuperuser

# Access admin panel at: http://127.0.0.1:8000/admin/
# API documentation at: http://127.0.0.1:8000/api/docs/

# Code formatting/linting
ruff check .
ruff format .
```

### Frontend (React + Vite)

```bash
cd frontend

# Install dependencies
npm install

# Development server (http://localhost:8080)
npm run dev

# Production build
npm run build

# Development build (for testing)
npm run build:dev

# Preview production build
npm run preview

# Linting
npm run lint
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

## Code Style

### Backend
- Uses `ruff` for linting and formatting
- Configured to ignore F403 (star imports) and F405 (undefined from star imports)
- Settings modules use star imports from base settings

### Frontend
- ESLint configured with TypeScript rules
- React hooks plugin for hooks linting
- Tailwind CSS for styling with custom configuration
- TypeScript with relaxed settings (noImplicitAny=false, strictNullChecks=false)

## Testing Checklist

When adding new features or modifying authentication:
1. Ensure OAuth flow works end-to-end (login → callback → token storage → profile fetch)
2. Verify token refresh logic handles expired access tokens correctly
3. Test protected routes redirect unauthenticated users
4. Verify CORS settings allow frontend-backend communication
5. Check that user data persists correctly in database
6. Test logout clears tokens and redirects appropriately
