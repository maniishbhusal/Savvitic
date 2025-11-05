# Token Management System

## Overview

Savvitic implements a comprehensive dual-token management system:
1. **JWT Tokens** - For authenticating with your Django backend
2. **Reddit OAuth Tokens** - For accessing Reddit API on behalf of users

Both token types have automatic refresh mechanisms with race condition prevention and proactive expiration handling.

---

## 1. JWT Token Management (Your App Authentication)

### Configuration
- **Access Token Lifetime**: 60 minutes
- **Refresh Token Lifetime**: 7 days
- **Token Rotation**: Enabled (new refresh token issued on each refresh)
- **Blacklisting**: Old refresh tokens are blacklisted after rotation

### Frontend Implementation (`frontend/src/lib/api.ts`)

#### Features:
✅ **Automatic Token Refresh** - When access token expires (401 response)
✅ **Race Condition Prevention** - Only one refresh request at a time
✅ **Request Queueing** - Multiple failed requests wait for single refresh
✅ **Token Rotation** - Saves both new access and refresh tokens

#### How It Works:

```typescript
// When ANY API request gets 401:
1. First request starts token refresh (sets lock)
2. Concurrent requests queue up and wait
3. Refresh endpoint called with current refresh token
4. New access + refresh tokens received
5. All queued requests resume with new token
6. Lock released
```

#### Race Condition Prevention:

```typescript
let isRefreshing = false;  // Global lock
let refreshSubscribers = [];  // Queue of waiting requests

// Request 1: Starts refresh
if (isRefreshing) {
  // Request 2, 3, 4, etc.: Queue and wait
  return new Promise((resolve) => {
    addRefreshSubscriber((token) => {
      resolve(retryRequest(token));
    });
  });
}
```

#### Error Handling:
- If refresh fails → User logged out → Redirected to home page
- If no refresh token → User logged out
- Token refresh errors are caught and handled gracefully

---

## 2. Reddit Token Management (Reddit API Access)

### Configuration
- **Access Token Lifetime**: ~1 hour (set by Reddit)
- **Refresh Token**: Permanent (never expires)
- **Proactive Refresh**: 5 minutes before expiration

### Backend Implementation

#### User Model Methods (`backend/authentication/models.py`)

```python
# Properties for checking token status
user.has_reddit_auth  # Has valid Reddit tokens?
user.is_reddit_token_expired  # Is Reddit token expired?
user.needs_reddit_token_refresh  # Needs refresh? (5-min buffer)

# Method to refresh Reddit token
user.refresh_reddit_token()  # Returns new token data
```

#### API Endpoints (`/api/auth/reddit/...`)

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/refresh/` | POST | Manually refresh Reddit token |
| `/status/` | GET | Check token status + auto-refresh if needed |

#### Utility Functions (`backend/authentication/utils.py`)

**1. Mixin for Class-Based Views:**
```python
from authentication.utils import EnsureRedditTokenMixin

class FetchSavedPostsView(EnsureRedditTokenMixin, APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Reddit token is guaranteed fresh here
        reddit_token = request.user.reddit_access_token
        # Make Reddit API calls...
```

**2. Decorator for Function-Based Views:**
```python
from authentication.utils import ensure_reddit_token

@ensure_reddit_token
def my_reddit_view(request):
    # Reddit token is guaranteed fresh here
    reddit_token = request.user.reddit_access_token
    # Make Reddit API calls...
```

**3. Helper Function:**
```python
from authentication.utils import get_valid_reddit_token

def fetch_reddit_data(user):
    token = get_valid_reddit_token(user)  # Auto-refreshes if needed
    # Use token for Reddit API...
```

---

## Usage Examples

### Frontend: Making Authenticated API Calls

```typescript
import api from '@/lib/api';

// No token management needed - it's automatic!
const response = await api.get('/posts/saved/');

// Even if access token expired:
// 1. Gets 401 error
// 2. Automatically refreshes token
// 3. Retries original request
// 4. Returns response
```

### Backend: Implementing Reddit API Views

**Example 1: Using Mixin**
```python
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from authentication.utils import EnsureRedditTokenMixin
import requests

class SyncSavedPostsView(EnsureRedditTokenMixin, APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # Token is automatically refreshed if needed
        reddit_token = request.user.reddit_access_token

        # Call Reddit API
        headers = {
            'Authorization': f'Bearer {reddit_token}',
            'User-Agent': 'Savvitic/1.0'
        }
        response = requests.get(
            'https://oauth.reddit.com/user/me/saved',
            headers=headers
        )

        # Process and save posts...
        return Response({'message': 'Sync complete'})
```

**Example 2: Using Decorator**
```python
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from authentication.utils import ensure_reddit_token

@api_view(['GET'])
@permission_classes([IsAuthenticated])
@ensure_reddit_token
def fetch_saved_posts(request):
    reddit_token = request.user.reddit_access_token
    # Make Reddit API calls...
```

**Example 3: Manual Token Management**
```python
def background_sync_task(user_id):
    user = User.objects.get(id=user_id)

    # Check if refresh needed
    if user.needs_reddit_token_refresh:
        try:
            user.refresh_reddit_token()
        except ValueError as e:
            # Handle refresh failure
            return

    # Use fresh token
    reddit_token = user.reddit_access_token
    # Make Reddit API calls...
```

---

## User-Facing Features

### Frontend: Reddit Token Status Display

```typescript
import { useAuth } from '@/contexts/AuthContext';

const Dashboard = () => {
  const { user } = useAuth();

  return (
    <div>
      {user?.has_reddit_auth ? (
        <div>
          <p>Reddit: Connected</p>
          {user.needs_reddit_token_refresh && (
            <p>Token expires soon, will auto-refresh</p>
          )}
          {user.is_reddit_token_expired && (
            <p>Token expired, will refresh on next API call</p>
          )}
        </div>
      ) : (
        <Button onClick={connectReddit}>Connect Reddit</Button>
      )}
    </div>
  );
};
```

### Backend: User Profile Response

```json
{
  "id": 1,
  "username": "john_doe",
  "email": "john@reddit.placeholder.com",
  "reddit_id": "abc123",
  "has_reddit_auth": true,
  "is_reddit_token_expired": false,
  "needs_reddit_token_refresh": false,
  "reddit_token_expires_at": "2025-11-05T14:30:00Z"
}
```

---

## Testing

### Test JWT Race Condition Fix

```typescript
// Simulate 5 concurrent requests when token is expired
const promises = [
  api.get('/posts/1'),
  api.get('/posts/2'),
  api.get('/posts/3'),
  api.get('/posts/4'),
  api.get('/posts/5'),
];

const results = await Promise.all(promises);
// Expected: All requests succeed
// Only ONE token refresh call made
```

### Test Reddit Token Refresh

```python
# Test automatic refresh
user = User.objects.get(username='test_user')
user.reddit_token_expires_at = timezone.now() + timedelta(minutes=2)
user.save()

# This will auto-refresh token (5-min buffer)
assert user.needs_reddit_token_refresh == True
user.refresh_reddit_token()
assert user.needs_reddit_token_refresh == False
```

---

## Security Considerations

### JWT Tokens
✅ Rotating refresh tokens (prevents reuse)
✅ Blacklisting old tokens (prevents replay attacks)
✅ Short access token lifetime (60 min)
✅ Secure storage (localStorage with proper origin isolation)

### Reddit Tokens
✅ Stored server-side only (never sent to frontend)
✅ Automatic refresh (no manual intervention)
✅ HTTPS required for OAuth callback
✅ State validation (CSRF protection)

---

## Troubleshooting

### User Gets Logged Out Unexpectedly
**Possible Causes:**
- Refresh token expired (7 days)
- Refresh token blacklisted (due to race condition - now fixed)
- Backend token refresh endpoint down

**Solution:**
- Check browser console for refresh errors
- Check backend logs for token refresh failures
- Verify `SIMPLE_JWT` settings are correct

### Reddit API Calls Fail with 401
**Possible Causes:**
- Reddit token expired and refresh failed
- User revoked app access on Reddit
- Reddit API outage

**Solution:**
- Check `user.is_reddit_token_expired`
- Try calling `/api/auth/reddit/status/` to auto-refresh
- Ask user to reconnect Reddit account

---

## Future Enhancements

### Optional: Proactive JWT Token Refresh
Currently, JWT tokens refresh on-demand (when 401 occurs). Could implement:
- Background timer to refresh 5 minutes before expiration
- Reduces first-request delay after token expires
- Implementation: `setInterval` in frontend with refresh call

### Optional: Token Refresh Notifications
- Show toast notification when tokens are refreshed
- Display countdown timer for token expiration
- Prompt user to reconnect if refresh fails

---

## Summary

✅ **JWT Tokens**: Fully automatic, race-condition safe, seamless UX
✅ **Reddit Tokens**: Proactive refresh, multiple usage patterns, developer-friendly
✅ **Zero User Intervention**: Both systems work transparently
✅ **Production Ready**: Error handling, security, testing covered
