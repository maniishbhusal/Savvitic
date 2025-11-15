# Email Verification System

**Last Updated:** December 2024

This document explains how the email verification system works in Savvitic, including token generation, validation, and security mechanisms.

---

## Overview

Savvitic uses a **single-token** email verification system where only one verification token is valid per user at any given time. When a new verification email is requested, the previous token is invalidated automatically.

This is a secure, industry-standard approach used by major platforms like GitHub, Gmail, and most modern web applications.

---

## Database Schema

### User Model Fields

Each user has the following email verification fields in `authentication/models.py`:

```python
class User(AbstractUser):
    # Email field (Django built-in)
    email = models.EmailField(...)

    # Email verification fields
    email_verified = models.BooleanField(
        default=False,
        help_text="Whether the user email has been verified"
    )
    email_collection_completed = models.BooleanField(
        default=False,
        help_text="Whether user has completed email collection during onboarding"
    )
    email_verification_token = models.CharField(
        max_length=64,
        null=True,
        blank=True,
        help_text="Token for email verification (single-use)"
    )
    email_verification_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the verification email was sent"
    )
    email_notifications_enabled = models.BooleanField(
        default=False,
        help_text="Enable email notifications for reminders"
    )
```

**Key Design Principle:** Only **ONE** token is stored per user. Generating a new token overwrites the previous one.

---

## How It Works

### 1. Token Generation

When a verification email is sent (first time or resend), `generate_verification_token()` is called:

**Location:** `backend/authentication/models.py:110-115`

```python
def generate_verification_token(self):
    """Generate and save a new email verification token"""
    # Generate cryptographically secure random token (32 bytes, URL-safe)
    self.email_verification_token = secrets.token_urlsafe(32)

    # Record when token was created (for expiration check)
    self.email_verification_sent_at = timezone.now()

    # Save to database (OVERWRITES any previous token)
    self.save(update_fields=['email_verification_token', 'email_verification_sent_at'])

    return self.email_verification_token
```

**Example Token:** `AbCd123XyZ456PqRsT...` (43 characters)

**Critical Behavior:** This **replaces** any existing token in the database. Old tokens become invalid immediately.

---

### 2. Email Sent to User

The user receives an email with a verification link:

```
Subject: Verify your email address for Savvitic

Click the link below to verify your email:
http://localhost:8080/verify-email/AbCd123XyZ456PqRsT...

This link expires in 24 hours.
```

**Frontend URL:** `/verify-email/{token}`
**Backend Endpoint:** `GET /api/auth/verify-email/{token}/`

---

### 3. User Clicks "Resend Verification Email"

When the user clicks "Resend Verification Email" in the frontend:

**What Happens:**

1. Frontend calls: `POST /api/auth/send-verification-email/`
2. Backend generates **NEW** token: `PqRs456WxY789AbCdE...`
3. **OLD** token `AbCd123XyZ456PqRsT...` is **overwritten** in database
4. New email sent with new link

**Database State:**

```python
# BEFORE resend:
user.email_verification_token = "AbCd123XyZ456PqRsT..."
user.email_verification_sent_at = "2024-12-20 10:00:00"

# AFTER resend (old token GONE):
user.email_verification_token = "PqRs456WxY789AbCdE..."  # NEW TOKEN
user.email_verification_sent_at = "2024-12-20 10:30:00"  # UPDATED TIME
```

---

### 4. User Clicks OLD Link (After Resend)

**Scenario:** User receives 2 emails and clicks the first (old) link.

**Backend Logic:** `backend/authentication/views.py:528-575`

```python
class VerifyEmailView(APIView):
    def get(self, request, token):
        try:
            # Try to find user with this token
            user = User.objects.get(
                email_verification_token=token,  # Looking for OLD token
                email_verified=False
            )

            # This will FAIL because old token no longer exists!

        except User.DoesNotExist:
            # Old token not found in database
            logger.warning(f"Invalid or already used verification token: {token[:10]}...")

            # Redirect to error page
            return redirect(f"{frontend_url}/verify-email-error?reason=invalid")
```

**Result:** User sees an error page saying the link is invalid.

**Why?** The database query fails because:
- Old token: `AbCd123XyZ456PqRsT...` (not in database anymore)
- Database has: `PqRs456WxY789AbCdE...` (new token)
- `User.objects.get()` raises `DoesNotExist` exception

---

### 5. User Clicks NEW Link (Correct Flow)

**Scenario:** User clicks the most recent verification link.

**Backend Logic:**

```python
# Step 1: Find user by token
user = User.objects.get(
    email_verification_token="PqRs456WxY789AbCdE...",  # ✅ FOUND!
    email_verified=False
)

# Step 2: Check if token is expired (24 hours)
if user.is_email_verification_expired:
    return redirect(f"{frontend_url}/verify-email-error?reason=expired")

# Step 3: Verify email and clear token
user.email_verified = True
user.email_verification_token = None  # Clear token (single-use)
user.email_verification_sent_at = None
user.email_notifications_enabled = True  # Auto-enable notifications
user.save()

# Step 4: Redirect to success page
return redirect(f"{frontend_url}/verify-email-success")
```

**Result:**
- Email marked as verified
- Token cleared (can't be reused)
- Email notifications automatically enabled
- User redirected to success page

---

## Token Expiration

Tokens expire after **24 hours** from `email_verification_sent_at`.

**Location:** `backend/authentication/models.py:96-103`

```python
@property
def is_email_verification_expired(self):
    """Check if email verification token is expired (24 hours)"""
    from django.conf import settings

    if not self.email_verification_sent_at:
        return True  # No token sent = expired

    # Get expiry hours from settings (default 24)
    expiry_hours = getattr(settings, 'EMAIL_VERIFICATION_EXPIRY_HOURS', 24)

    # Calculate expiration time
    expiry_time = self.email_verification_sent_at + timedelta(hours=expiry_hours)

    # Check if current time is past expiration
    return timezone.now() >= expiry_time
```

**Example Timeline:**

```
Token generated:  2024-12-20 10:00:00
Expiration time:  2024-12-21 10:00:00 (24 hours later)

User clicks link: 2024-12-21 09:59:00 → ✅ VALID
User clicks link: 2024-12-21 10:01:00 → ❌ EXPIRED
```

**Expired Link Error:** User sees `/verify-email-error?reason=expired` with message to request a new verification email.

---

## Security Features

### 1. Cryptographically Secure Tokens

Uses Python's `secrets.token_urlsafe(32)` which generates:
- 32 random bytes (256 bits of entropy)
- URL-safe base64 encoding
- ~43 characters long
- Practically impossible to guess (2^256 possible values)

### 2. Single-Use Tokens

Once a token is used for verification:
```python
user.email_verification_token = None  # Cleared immediately
```

The token cannot be reused, even within the 24-hour window.

### 3. Token Invalidation on Resend

New token generation **overwrites** the old one:
```python
# This line invalidates ALL previous tokens
self.email_verification_token = secrets.token_urlsafe(32)
```

No need to track or manually invalidate old tokens.

### 4. Public Endpoint (No Auth Required)

```python
class VerifyEmailView(APIView):
    permission_classes = []  # Anyone can verify with valid token
    authentication_classes = []
```

Users can verify email without logging in first. The token itself is the authentication mechanism.

### 5. Time-Based Expiration

Tokens expire after 24 hours to limit the attack window.

---

## API Endpoints

### Send/Resend Verification Email

**Endpoint:** `POST /api/auth/send-verification-email/`
**Auth:** Required (IsAuthenticated)
**Location:** `backend/authentication/views.py:485-521`

**Request:**
```http
POST /api/auth/send-verification-email/
Authorization: Bearer {access_token}
```

**Response (Success):**
```json
{
  "message": "Verification email sent successfully",
  "email": "user@example.com",
  "expires_in_hours": 24
}
```

**Response (Error - Already Verified):**
```json
{
  "error": "Email already verified",
  "code": "ALREADY_VERIFIED"
}
```

**Response (Error - Rate Limited):**
```json
{
  "error": "Please wait before requesting another verification email",
  "code": "RATE_LIMIT_EXCEEDED"
}
```

**Rate Limiting:** Users must wait 60 seconds between resend requests (enforced by frontend cooldown).

---

### Verify Email via Token

**Endpoint:** `GET /api/auth/verify-email/{token}/`
**Auth:** None (Public)
**Location:** `backend/authentication/views.py:523-583`

**Request:**
```http
GET /api/auth/verify-email/PqRs456WxY789AbCdE.../
```

**Response (Success):**
```http
HTTP 302 Found
Location: http://localhost:8080/verify-email-success
```

**Response (Invalid Token):**
```http
HTTP 302 Found
Location: http://localhost:8080/verify-email-error?reason=invalid
```

**Response (Expired Token):**
```http
HTTP 302 Found
Location: http://localhost:8080/verify-email-error?reason=expired
```

---

## Frontend Components

### EmailVerificationBanner

**Location:** `frontend/src/components/auth/EmailVerificationBanner.tsx`

Persistent banner shown to unverified users across all pages.

**Features:**
- Only shown if `user.email_collection_completed && !user.email_verified`
- "Resend verification email" button
- Link to Settings page
- Dismissible (stores in localStorage)

---

### NotificationPreferences

**Location:** `frontend/src/components/reminders/NotificationPreferences.tsx`

Shows email verification status and resend button in Settings.

**Features:**
- Email input field with verification badge
- Resend verification button with 60-second cooldown
- Warning alert for unverified emails
- Auto-refresh user data after sending

**Cooldown Timer:**
```typescript
const [canResendVerification, setCanResendVerification] = useState(true);
const [resendCooldown, setResendCooldown] = useState(0);

const handleResendVerification = async () => {
  await sendVerificationEmail();

  // Start 60-second cooldown
  setCanResendVerification(false);
  setResendCooldown(60);

  // Countdown every second
  useEffect(() => {
    if (resendCooldown > 0) {
      setTimeout(() => setResendCooldown(resendCooldown - 1), 1000);
    } else {
      setCanResendVerification(true);
    }
  }, [resendCooldown]);
};
```

---

### EmailVerificationHandler

**Location:** `frontend/src/components/auth/EmailVerificationHandler.tsx`

Handles `/verify-email/{token}` route by calling backend endpoint.

**Flow:**
```typescript
useEffect(() => {
  const token = window.location.pathname.split('/').pop();

  // Call backend endpoint (redirects to success/error page)
  window.location.href = `${API_URL}/auth/verify-email/${token}/`;
}, []);
```

---

## Common Scenarios

### Scenario 1: Happy Path

1. User signs up → Email collected during onboarding
2. Backend sends verification email with token `ABC123...`
3. User clicks link within 24 hours
4. Email marked as verified
5. Email notifications auto-enabled
6. User redirected to success page

---

### Scenario 2: Lost Email

1. User signs up but doesn't receive email (spam filter)
2. User goes to Settings → Email Notifications
3. User clicks "Resend Verification Email"
4. New token `XYZ789...` generated (old token `ABC123...` invalidated)
5. User receives new email
6. User clicks new link → Success

---

### Scenario 3: Multiple Resends

1. User requests verification email → Token: `TOKEN_1`
2. User waits 60 seconds, requests again → Token: `TOKEN_2` (TOKEN_1 invalid)
3. User waits 60 seconds, requests again → Token: `TOKEN_3` (TOKEN_2 invalid)
4. User clicks link from first email → **ERROR** (TOKEN_1 not in database)
5. User clicks link from third email → **SUCCESS** (TOKEN_3 is current)

**Only the most recent link works.**

---

### Scenario 4: Expired Token

1. User signs up on Dec 20 at 10:00 AM
2. Token sent: `TOKEN_ABC...`
3. User clicks link on Dec 22 at 11:00 AM (25 hours later)
4. Backend checks: `is_email_verification_expired` → `True`
5. User redirected to `/verify-email-error?reason=expired`
6. User clicks "Request new verification email"
7. New token generated, user verifies successfully

---

## Testing

### Unit Tests

**Location:** `backend/authentication/test_email_verification.py`

Key test cases:
- `test_verify_email_success` - Valid token verification
- `test_verify_email_invalid_token` - Invalid/old token rejection
- `test_verify_email_expired_token` - Expired token rejection
- `test_verify_email_already_verified` - Already verified user
- `test_resend_verification_email_invalidates_old` - Token invalidation on resend

**Run tests:**
```bash
cd backend
python -m pytest authentication/test_email_verification.py -v
```

---

### Manual Testing

**Test Token Invalidation:**

1. Start Django shell:
```bash
cd backend
python manage.py shell
```

2. Generate first token:
```python
from authentication.models import User
user = User.objects.get(email='test@example.com')

token1 = user.generate_verification_token()
print(f"Token 1: {token1}")
print(f"Sent at: {user.email_verification_sent_at}")
```

3. Generate second token:
```python
token2 = user.generate_verification_token()
print(f"Token 2: {token2}")
print(f"Token 1 == Token 2: {token1 == token2}")  # False
print(f"Current token in DB: {user.email_verification_token}")  # Same as token2
```

4. Try to verify with old token:
```python
try:
    old_user = User.objects.get(email_verification_token=token1)
    print("Found user with token1")  # Won't print
except User.DoesNotExist:
    print("Token1 is invalid!")  # ✅ This will print
```

5. Verify with new token:
```python
new_user = User.objects.get(email_verification_token=token2)
print(f"Found user: {new_user.email}")  # ✅ Works
```

---

## Configuration

### Environment Variables

**Backend `.env`:**
```bash
# Email verification expiry (hours)
EMAIL_VERIFICATION_EXPIRY_HOURS=24

# Frontend URL for redirects
FRONTEND_URL=http://localhost:8080

# Email backend (development uses console)
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
DEFAULT_FROM_EMAIL=Savvitic <noreply@savvitic.com>
```

---

## Troubleshooting

### Issue: User says verification link doesn't work

**Debug Steps:**

1. Check if token is in database:
```python
user = User.objects.get(email='user@example.com')
print(f"Current token: {user.email_verification_token}")
print(f"Sent at: {user.email_verification_sent_at}")
print(f"Is expired: {user.is_email_verification_expired}")
```

2. Check server logs for token mismatch:
```
WARNING: Invalid or already used verification token: PqRs456Wx...
```

3. Possible causes:
   - User clicked old link after resending
   - Token expired (>24 hours old)
   - User already verified (check `email_verified=True`)

**Solution:** Ask user to request a new verification email.

---

### Issue: Verification email not received

**Debug Steps:**

1. Check email backend in development:
```bash
# In development, emails print to console
cd backend
python manage.py runserver

# Look for email output in terminal
```

2. Check if email was sent:
```python
user = User.objects.get(email='user@example.com')
print(f"Email verification sent at: {user.email_verification_sent_at}")
```

3. Check Celery task (if using async):
```bash
# Check Celery worker logs
celery -A config worker -l info
```

**Production:** Check email service (SendGrid, Mailgun, etc.) delivery logs.

---

## Best Practices

### For Developers

1. ✅ **Always use `generate_verification_token()`** - Don't manually create tokens
2. ✅ **Clear token after verification** - Prevents reuse attacks
3. ✅ **Use timezone.now()** - Consistent timestamps for expiration
4. ✅ **Log verification attempts** - Helpful for debugging and security monitoring
5. ✅ **Use HTTPS in production** - Tokens in URLs must be encrypted

### For Production Deployment

1. ✅ Set `EMAIL_VERIFICATION_EXPIRY_HOURS=24` (or lower for high security)
2. ✅ Use a real email service (SendGrid, AWS SES, Mailgun)
3. ✅ Enable HTTPS redirects (`SECURE_SSL_REDIRECT=True`)
4. ✅ Monitor verification success rates
5. ✅ Set up SPF/DKIM/DMARC for email deliverability

---

## Related Documentation

- Email Collection Flow: `.claude/CLAUDE.md` (lines 19-48)
- User Model: `backend/authentication/models.py`
- Verification Views: `backend/authentication/views.py` (lines 485-583)
- Frontend Components: `frontend/src/components/auth/`
- Email Templates: `backend/authentication/templates/email/`

---

## Summary

**Key Takeaways:**

✅ **Single-Token System:** Only one verification token exists per user at any time
✅ **Token Invalidation:** Generating a new token automatically invalidates the old one
✅ **24-Hour Expiration:** Tokens expire 24 hours after generation
✅ **Single-Use:** Tokens are cleared after successful verification
✅ **Cryptographically Secure:** Uses `secrets.token_urlsafe(32)` for 256-bit entropy
✅ **Public Endpoint:** No authentication required to verify email (token is the auth)

**This design ensures:**
- Security: Only the latest link works
- Simplicity: No need to track multiple tokens
- User-Friendly: Users can always request a fresh link
- Industry Standard: Same approach as GitHub, Gmail, etc.
