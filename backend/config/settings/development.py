from .base import *

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = "django-insecure-+=)a=my+n3+*#e1t1zj59qi(13oskaoq(oyntu9wtz)1@k#yum"

ALLOWED_HOSTS = ["localhost", "0.0.0.0", "127.0.0.1", " 1c6bee823286.ngrok-free.app"]

# CORS settings
CORS_ALLOWED_ORIGINS = os.getenv('CORS_ALLOWED_ORIGINS', 'http://localhost:8080').split(',')
CORS_ALLOW_CREDENTIALS = True

# Django Debug Toolbar (only when not running tests)
import sys
TESTING = 'pytest' in sys.modules or 'test' in sys.argv

if not TESTING:
    INSTALLED_APPS += [
        'debug_toolbar',
    ]

    MIDDLEWARE += [
        'debug_toolbar.middleware.DebugToolbarMiddleware',
    ]

    # Internal IPs for Debug Toolbar
    INTERNAL_IPS = [
        '127.0.0.1',
        'localhost',
    ]

    # Debug Toolbar Configuration
    DEBUG_TOOLBAR_CONFIG = {
        'SHOW_TOOLBAR_CALLBACK': lambda request: DEBUG,
    }

# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# Email backend for development
# Option 1: Console backend - prints to Celery worker console
# EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Option 2: File backend - saves emails to files (easier to see in development)
EMAIL_BACKEND = "django.core.mail.backends.filebased.EmailBackend"
EMAIL_FILE_PATH = BASE_DIR.parent / "sent_emails"  # Emails saved to backend/sent_emails/

# DodoPayments webhook verification bypass for local development with ngrok
# SECURITY: This should NEVER be True in production!
# Ngrok modifies requests which breaks webhook signature verification.
# For production, always use proper signature verification.
BYPASS_WEBHOOK_VERIFICATION = True
