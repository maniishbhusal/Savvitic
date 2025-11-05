# Savvitic Backend

Django REST Framework backend for Savvitic - a Reddit saved posts search engine.

## 📋 Table of Contents

- [Overview](#overview)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Setup Instructions](#setup-instructions)
- [Configuration](#configuration)
- [API Endpoints](#api-endpoints)
- [Authentication](#authentication)
- [Database Models](#database-models)
- [Development](#development)
- [Deployment](#deployment)

## 🎯 Overview

The Savvitic backend is a Django 5.2.7 application that provides:
- RESTful API for the frontend
- Reddit OAuth 2.0 authentication
- JWT token-based session management
- User data management
- API documentation with OpenAPI/Swagger

## 🛠 Tech Stack

- **Framework**: Django 5.2.7
- **API**: Django REST Framework 3.16.1
- **Authentication**:
  - Reddit OAuth 2.0 (via `requests` library)
  - JWT tokens (`djangorestframework-simplejwt` 5.5.1)
- **Database**: SQLite (development) / PostgreSQL (production recommended)
- **API Documentation**: drf-spectacular 0.29.0 (OpenAPI 3.0)
- **CORS**: django-cors-headers 4.9.0
- **Environment**: python-dotenv 1.2.1
- **Code Quality**: Ruff (configured in pyproject.toml)

## 📁 Project Structure

```
backend/
├── authentication/              # Authentication app
│   ├── __init__.py
│   ├── admin.py                # Django admin configuration
│   ├── apps.py                 # App configuration
│   ├── models.py               # User model with Reddit OAuth fields
│   ├── serializers.py          # API serializers (User, Token)
│   ├── urls.py                 # Auth API routes
│   └── views.py                # OAuth flow & user endpoints
├── config/                     # Project configuration
│   ├── settings/
│   │   ├── __init__.py
│   │   ├── base.py            # Shared settings
│   │   ├── development.py     # Development settings
│   │   └── production.py      # Production settings
│   ├── __init__.py
│   ├── asgi.py                # ASGI configuration
│   ├── urls.py                # Root URL configuration
│   └── wsgi.py                # WSGI configuration
├── .gitignore                 # Git ignore rules
├── manage.py                  # Django management script
├── pyproject.toml             # Ruff configuration
├── requirements.txt           # Python dependencies
└── README.md                  # This file
```

## 🚀 Setup Instructions

### Prerequisites

- Python 3.9 or higher
- pip (Python package manager)
- Reddit application credentials (see [Reddit App Setup](#reddit-app-setup))

### 1. Reddit App Setup

Before starting, you need to create a Reddit application:

1. Go to https://www.reddit.com/prefs/apps
2. Click "Create App" or "Create Another App"
3. Fill in the details:
   - **name**: Savvitic (or any name you prefer)
   - **App type**: Select "web app"
   - **description**: Optional
   - **about url**: Optional
   - **redirect uri**: `http://127.0.0.1:8000/api/auth/reddit/callback/`
4. Click "Create app"
5. Note down your:
   - **Client ID**: The string under your app name
   - **Client Secret**: Click "edit" to see it

### 2. Installation

```bash
# Navigate to backend directory
cd backend

# Create a virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Configuration

Create a `.env` file in the `backend/` directory:

```bash
# Create .env file
touch .env  # On Windows: type nul > .env
```

Add the following environment variables:

```env
# Django Settings
SECRET_KEY=your-super-secret-key-here-change-this-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:8080

# Reddit OAuth Credentials
REDDIT_CLIENT_ID=your-reddit-client-id
REDDIT_CLIENT_SECRET=your-reddit-client-secret
REDDIT_REDIRECT_URI=http://127.0.0.1:8000/api/auth/reddit/callback/

# Frontend URL (for OAuth redirects)
FRONTEND_URL=http://localhost:8080

# Database (Optional - defaults to SQLite)
# DATABASE_URL=postgresql://user:password@localhost:5432/savvitic
```

> **Security Note**: Generate a strong `SECRET_KEY` using:
> ```bash
> python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
> ```

### 4. Database Setup

```bash
# Run migrations to create database tables
python manage.py migrate

# Create a superuser for Django admin (optional but recommended)
python manage.py createsuperuser
```

### 5. Start Development Server

```bash
# Start the Django development server
python manage.py runserver

# Server will start at http://127.0.0.1:8000
```

### 6. Verify Installation

- **API Root**: http://127.0.0.1:8000/api/
- **API Documentation**: http://127.0.0.1:8000/api/docs/
- **Django Admin**: http://127.0.0.1:8000/admin/

## ⚙️ Configuration

### Settings Structure

The project uses environment-based settings:

- **`config/settings/base.py`**: Shared settings for all environments
- **`config/settings/development.py`**: Development-specific settings (DEBUG=True, SQLite)
- **`config/settings/production.py`**: Production settings (DEBUG=False, PostgreSQL recommended)

The active settings module is determined by the `DJANGO_SETTINGS_MODULE` environment variable, which defaults to `config.settings.development`.

### Key Settings

#### CORS Configuration
```python
# Configured in base.py
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=["http://localhost:8080"])
CORS_ALLOW_CREDENTIALS = True
```

#### JWT Configuration
```python
# Access token lifetime: 60 minutes
# Refresh token lifetime: 7 days
# Tokens are rotated on refresh
# Old refresh tokens are blacklisted
```

#### Reddit OAuth Scopes
```python
SCOPES = ["identity", "history", "read", "save"]
```

## 🔌 API Endpoints

### Authentication

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| `GET` | `/api/auth/reddit/login/` | Initiate Reddit OAuth flow | No |
| `GET` | `/api/auth/reddit/callback/` | OAuth callback handler | No |
| `GET` | `/api/auth/user/` | Get current user profile | Yes (JWT) |
| `POST` | `/api/auth/token/refresh/` | Refresh JWT access token | Yes (Refresh Token) |

### API Documentation

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/docs/` | Swagger UI (interactive API docs) |
| `GET` | `/api/schema/` | OpenAPI schema (JSON) |

### Authentication Flow

1. **Initiate OAuth**: `GET /api/auth/reddit/login/`
   - Returns: `{ "auth_url": "https://reddit.com/api/v1/authorize?..." }`

2. **User Authorizes on Reddit**: Redirects to Reddit OAuth page

3. **OAuth Callback**: `GET /api/auth/reddit/callback/?code=...&state=...`
   - Validates OAuth state (CSRF protection)
   - Exchanges code for Reddit tokens
   - Creates/updates User with Reddit data
   - Generates JWT tokens
   - Redirects to frontend with tokens: `{FRONTEND_URL}/?access={token}&refresh={token}`

4. **Get User Profile**: `GET /api/auth/user/`
   - Headers: `Authorization: Bearer {access_token}`
   - Returns: User object with Reddit info

5. **Refresh Token**: `POST /api/auth/token/refresh/`
   - Body: `{ "refresh": "{refresh_token}" }`
   - Returns: `{ "access": "{new_access_token}", "refresh": "{new_refresh_token}" }`

## 🔐 Authentication

### Custom User Model

Located in `authentication/models.py`, the custom User model extends Django's `AbstractUser`:

```python
class User(AbstractUser):
    reddit_id = models.CharField(max_length=20, unique=True, null=True, blank=True)
    reddit_access_token = models.TextField(null=True, blank=True)
    reddit_refresh_token = models.TextField(null=True, blank=True)
    reddit_token_expires_at = models.DateTimeField(null=True, blank=True)

    @property
    def has_reddit_auth(self):
        """Check if user has valid Reddit authentication"""
        # Implementation checks token expiration
```

### OAuth State Management

The `OAuthState` model prevents CSRF attacks:
- Stores temporary state tokens (10-minute expiration)
- Single-use tokens (marked as `used=True` after validation)
- Expired states are cleaned up automatically

### JWT Authentication

- Uses `rest_framework_simplejwt.authentication.JWTAuthentication`
- Access tokens expire after 60 minutes
- Refresh tokens expire after 7 days
- Rotating refresh tokens (old tokens blacklisted on refresh)

## 💾 Database Models

### User Model
- Extends Django's `AbstractUser`
- Stores Reddit OAuth credentials
- Fields: `reddit_id`, `reddit_access_token`, `reddit_refresh_token`, `reddit_token_expires_at`

### OAuthState Model
- Temporary OAuth state storage
- Fields: `state`, `created_at`, `expires_at`, `used`
- Automatically cleaned up after expiration

## 🔨 Development

### Running the Development Server

```bash
# Standard server (http://127.0.0.1:8000)
python manage.py runserver

# Custom port
python manage.py runserver 8080

# Listen on all interfaces
python manage.py runserver 0.0.0.0:8000
```

### Database Operations

```bash
# Create migrations after model changes
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Reset database (warning: deletes all data)
rm db.sqlite3
python manage.py migrate

# Create superuser
python manage.py createsuperuser
```

### Django Shell

```bash
# Access Django shell for testing
python manage.py shell

# Example: Query users
>>> from authentication.models import User
>>> User.objects.all()
```

### Code Quality

```bash
# Format code with Ruff
ruff format .

# Lint code
ruff check .

# Fix auto-fixable issues
ruff check --fix .
```

### Creating New Apps

```bash
# Create a new Django app
python manage.py startapp <app_name>

# Then add to INSTALLED_APPS in config/settings/base.py
```

## 🚀 Deployment

### Production Checklist

1. **Environment Variables**
   ```env
   DEBUG=False
   SECRET_KEY=<strong-random-key>
   ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
   DATABASE_URL=postgresql://user:pass@host:5432/dbname
   REDDIT_REDIRECT_URI=https://yourdomain.com/api/auth/reddit/callback/
   FRONTEND_URL=https://yourdomain.com
   CORS_ALLOWED_ORIGINS=https://yourdomain.com
   ```

2. **Database**
   - Use PostgreSQL in production (not SQLite)
   - Run migrations: `python manage.py migrate`

3. **Static Files**
   ```bash
   python manage.py collectstatic --noinput
   ```

4. **Security**
   - Set `DEBUG=False`
   - Use a strong `SECRET_KEY`
   - Configure `ALLOWED_HOSTS`
   - Use HTTPS for all connections
   - Set proper CORS origins

5. **Web Server**
   - Use Gunicorn or uWSGI as WSGI server
   - Example Gunicorn command:
     ```bash
     gunicorn config.wsgi:application --bind 0.0.0.0:8000
     ```

6. **Process Manager**
   - Use systemd, supervisord, or similar to keep the server running

### Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SECRET_KEY` | Yes | - | Django secret key |
| `DEBUG` | No | `False` | Debug mode (set to `True` in dev) |
| `ALLOWED_HOSTS` | Yes | - | Comma-separated list of allowed hosts |
| `DATABASE_URL` | No | SQLite | PostgreSQL connection string |
| `REDDIT_CLIENT_ID` | Yes | - | Reddit app client ID |
| `REDDIT_CLIENT_SECRET` | Yes | - | Reddit app client secret |
| `REDDIT_REDIRECT_URI` | Yes | - | OAuth callback URL |
| `FRONTEND_URL` | Yes | - | Frontend URL for redirects |
| `CORS_ALLOWED_ORIGINS` | Yes | - | Comma-separated allowed origins |

## 🐛 Troubleshooting

### Common Issues

**1. "ModuleNotFoundError: No module named 'authentication'"**
- Make sure you're in the correct directory and virtual environment is activated
- Run `pip install -r requirements.txt`

**2. "django.db.utils.OperationalError: no such table"**
- Run migrations: `python manage.py migrate`

**3. "CORS errors in browser console"**
- Verify `CORS_ALLOWED_ORIGINS` in `.env` matches your frontend URL
- Ensure `django-cors-headers` is installed and configured

**4. "OAuth redirect mismatch"**
- Check that `REDDIT_REDIRECT_URI` in `.env` matches the redirect URI in your Reddit app settings
- Ensure the URL is exactly the same (including trailing slash)

**5. "Invalid JWT token"**
- Token might be expired - frontend should refresh it automatically
- Check that `SECRET_KEY` hasn't changed (this invalidates all tokens)

### Debug Mode

To enable detailed error messages, set `DEBUG=True` in `.env` (development only).

### Logs

Django prints logs to the console. For production, configure logging in `config/settings/production.py`.

## 📚 Additional Resources

- [Django Documentation](https://docs.djangoproject.com/)
- [Django REST Framework](https://www.django-rest-framework.org/)
- [Reddit API Documentation](https://www.reddit.com/dev/api/)
- [Simple JWT Documentation](https://django-rest-framework-simplejwt.readthedocs.io/)

## 🤝 Contributing

When contributing to the backend:

1. Follow the existing code structure
2. Use Ruff for code formatting and linting
3. Write docstrings for new functions/classes
4. Create migrations for model changes
5. Update this README for significant changes

---

For more information, see the [main project README](../README.md).
