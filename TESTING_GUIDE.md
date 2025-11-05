# Testing Guide for Savvitic

## Why Testing Matters for Your SaaS

### The Business Case

**Scenario: Reddit OAuth Breaks in Production**
- ❌ Without Tests: Users can't login → Support tickets → Lost revenue → 3 hours debugging production
- ✅ With Tests: Test catches bug → Fix before deploy → Zero user impact → 10 minutes total

**ROI of Testing:**
- Initial time investment: 2-4 hours setting up + writing critical tests
- Time saved per bug caught: 1-3 hours (debugging production is slow)
- Break-even point: After catching just 2-3 bugs
- Long-term benefit: Confidence to ship faster, fewer production fires

### What Happens If You Don't Test

Real scenarios that WILL happen without tests:
1. You add a new feature → Accidentally break login → Users can't access app
2. You update dependencies → Token refresh stops working → Mass logouts
3. You refactor code → Reddit OAuth callback fails → No new signups
4. Another developer joins → Changes something → Everything breaks

---

## Backend Testing (Django)

### Setup

**1. Install Testing Dependencies**

Add to `requirements.txt`:
```
# Testing dependencies
pytest==8.0.0
pytest-django==4.8.0
pytest-cov==4.1.0
factory-boy==3.3.0
faker==24.0.0
```

**2. Create pytest Configuration**

Create `backend/pytest.ini`:
```ini
[tool:pytest]
DJANGO_SETTINGS_MODULE = config.settings.development
python_files = tests.py test_*.py *_tests.py
testpaths = authentication
addopts =
    --reuse-db
    --no-migrations
    --cov=.
    --cov-report=html
    --cov-report=term-missing
```

**3. Create conftest.py for Fixtures**

Create `backend/conftest.py`:
```python
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from datetime import timedelta
from django.utils import timezone

User = get_user_model()


@pytest.fixture
def api_client():
    """Provide an API client for testing"""
    return APIClient()


@pytest.fixture
def create_user():
    """Factory fixture for creating users"""
    def _create_user(username="testuser", **kwargs):
        defaults = {
            'email': f'{username}@test.com',
            'password': 'testpass123'
        }
        defaults.update(kwargs)
        password = defaults.pop('password')
        user = User.objects.create(**defaults)
        user.set_password(password)
        user.save()
        return user
    return _create_user


@pytest.fixture
def user(create_user):
    """Create a basic user"""
    return create_user()


@pytest.fixture
def reddit_user(create_user):
    """Create a user with Reddit authentication"""
    return create_user(
        username='reddit_user',
        reddit_id='test_reddit_id_123',
        reddit_access_token='test_access_token',
        reddit_refresh_token='test_refresh_token',
        reddit_token_expires_at=timezone.now() + timedelta(hours=1)
    )


@pytest.fixture
def authenticated_client(api_client, user):
    """Provide an authenticated API client"""
    from rest_framework_simplejwt.tokens import RefreshToken
    refresh = RefreshToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client
```

### Critical Tests to Write

**1. Authentication Tests**

Create `backend/authentication/test_authentication.py`:
```python
import pytest
from django.urls import reverse
from rest_framework import status
from authentication.models import OAuthState


@pytest.mark.django_db
class TestRedditOAuthFlow:
    """Test the complete Reddit OAuth flow"""

    def test_reddit_login_creates_state(self, api_client):
        """Test that login endpoint creates OAuth state"""
        url = reverse('authentication:reddit-login')
        response = api_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert 'auth_url' in response.data
        assert 'state' in response.data

        # Verify state was saved in database
        state = response.data['state']
        assert OAuthState.objects.filter(state=state).exists()

    def test_reddit_login_url_contains_required_params(self, api_client):
        """Test that OAuth URL has correct parameters"""
        url = reverse('authentication:reddit-login')
        response = api_client.get(url)

        auth_url = response.data['auth_url']
        assert 'client_id=' in auth_url
        assert 'redirect_uri=' in auth_url
        assert 'scope=' in auth_url
        assert 'state=' in auth_url
        assert 'duration=permanent' in auth_url

    def test_callback_rejects_invalid_state(self, api_client):
        """Test that callback rejects invalid OAuth state"""
        url = reverse('authentication:reddit-callback')
        response = api_client.get(url, {
            'code': 'test_code',
            'state': 'invalid_state'
        })

        # Should redirect to frontend with error
        assert response.status_code == status.HTTP_302_FOUND
        assert 'error=invalid_state' in response.url


@pytest.mark.django_db
class TestUserProfile:
    """Test user profile endpoint"""

    def test_unauthenticated_user_cannot_access_profile(self, api_client):
        """Test that profile requires authentication"""
        url = reverse('authentication:user-profile')
        response = api_client.get(url)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_authenticated_user_can_access_profile(self, authenticated_client, user):
        """Test that authenticated user can access their profile"""
        url = reverse('authentication:user-profile')
        response = authenticated_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data['username'] == user.username
        assert response.data['email'] == user.email

    def test_profile_includes_reddit_auth_status(self, authenticated_client, reddit_user):
        """Test that profile includes Reddit authentication info"""
        # Re-authenticate with reddit_user
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(reddit_user)
        authenticated_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')

        url = reverse('authentication:user-profile')
        response = authenticated_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data['has_reddit_auth'] is True
        assert response.data['reddit_id'] == 'test_reddit_id_123'
        assert 'reddit_token_expires_at' in response.data


@pytest.mark.django_db
class TestJWTTokenRefresh:
    """Test JWT token refresh functionality"""

    def test_token_refresh_returns_new_tokens(self, api_client, user):
        """Test that refresh endpoint returns new tokens"""
        from rest_framework_simplejwt.tokens import RefreshToken

        refresh = RefreshToken.for_user(user)
        url = reverse('token_refresh')

        response = api_client.post(url, {
            'refresh': str(refresh)
        })

        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data  # Token rotation

        # Old refresh token should be blacklisted
        # Trying to use it again should fail
        response2 = api_client.post(url, {
            'refresh': str(refresh)
        })
        assert response2.status_code == status.HTTP_401_UNAUTHORIZED
```

**2. Reddit Token Management Tests**

Create `backend/authentication/test_reddit_tokens.py`:
```python
import pytest
from django.utils import timezone
from datetime import timedelta
from unittest.mock import patch, Mock
from django.urls import reverse
from rest_framework import status


@pytest.mark.django_db
class TestRedditTokenProperties:
    """Test User model Reddit token properties"""

    def test_has_reddit_auth_returns_true_with_tokens(self, reddit_user):
        """Test has_reddit_auth with valid tokens"""
        assert reddit_user.has_reddit_auth is True

    def test_has_reddit_auth_returns_false_without_tokens(self, user):
        """Test has_reddit_auth without tokens"""
        assert user.has_reddit_auth is False

    def test_is_reddit_token_expired_with_expired_token(self, reddit_user):
        """Test token expiration detection"""
        reddit_user.reddit_token_expires_at = timezone.now() - timedelta(hours=1)
        reddit_user.save()

        assert reddit_user.is_reddit_token_expired is True

    def test_is_reddit_token_expired_with_valid_token(self, reddit_user):
        """Test valid token detection"""
        reddit_user.reddit_token_expires_at = timezone.now() + timedelta(hours=1)
        reddit_user.save()

        assert reddit_user.is_reddit_token_expired is False

    def test_needs_reddit_token_refresh_with_expiring_token(self, reddit_user):
        """Test refresh need with token expiring in 3 minutes"""
        reddit_user.reddit_token_expires_at = timezone.now() + timedelta(minutes=3)
        reddit_user.save()

        # Should need refresh (5-minute buffer)
        assert reddit_user.needs_reddit_token_refresh is True

    def test_needs_reddit_token_refresh_with_fresh_token(self, reddit_user):
        """Test no refresh needed with fresh token"""
        reddit_user.reddit_token_expires_at = timezone.now() + timedelta(hours=1)
        reddit_user.save()

        assert reddit_user.needs_reddit_token_refresh is False


@pytest.mark.django_db
class TestRedditTokenRefresh:
    """Test Reddit token refresh functionality"""

    @patch('authentication.models.requests.post')
    def test_refresh_reddit_token_success(self, mock_post, reddit_user):
        """Test successful Reddit token refresh"""
        # Mock Reddit API response
        mock_response = Mock()
        mock_response.json.return_value = {
            'access_token': 'new_access_token',
            'expires_in': 3600
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response

        # Refresh token
        result = reddit_user.refresh_reddit_token()

        # Verify new token was saved
        reddit_user.refresh_from_db()
        assert reddit_user.reddit_access_token == 'new_access_token'
        assert result['access_token'] == 'new_access_token'
        assert result['expires_in'] == 3600

    @patch('authentication.models.requests.post')
    def test_refresh_reddit_token_failure(self, mock_post, reddit_user):
        """Test Reddit token refresh failure"""
        # Mock Reddit API error
        mock_post.side_effect = Exception("Reddit API error")

        # Should raise ValueError
        with pytest.raises(ValueError, match="Failed to refresh Reddit token"):
            reddit_user.refresh_reddit_token()

    def test_refresh_reddit_token_without_refresh_token(self, user):
        """Test refresh fails without refresh token"""
        with pytest.raises(ValueError, match="No refresh token available"):
            user.refresh_reddit_token()


@pytest.mark.django_db
class TestRedditTokenEndpoints:
    """Test Reddit token API endpoints"""

    def test_token_status_endpoint(self, authenticated_client, reddit_user):
        """Test Reddit token status endpoint"""
        # Re-authenticate with reddit_user
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(reddit_user)
        authenticated_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')

        url = reverse('authentication:reddit-status')
        response = authenticated_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data['authenticated'] is True
        assert 'expires_at' in response.data

    @patch('authentication.models.requests.post')
    def test_manual_refresh_endpoint(self, mock_post, authenticated_client, reddit_user):
        """Test manual Reddit token refresh endpoint"""
        # Mock Reddit API response
        mock_response = Mock()
        mock_response.json.return_value = {
            'access_token': 'new_token',
            'expires_in': 3600
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response

        # Re-authenticate with reddit_user
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(reddit_user)
        authenticated_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')

        url = reverse('authentication:reddit-refresh')
        response = authenticated_client.post(url)

        assert response.status_code == status.HTTP_200_OK
        assert 'message' in response.data
        assert 'expires_at' in response.data
```

**3. Model Tests**

Create `backend/authentication/test_models.py`:
```python
import pytest
from django.contrib.auth import get_user_model
from authentication.models import OAuthState
from django.utils import timezone
from datetime import timedelta

User = get_user_model()


@pytest.mark.django_db
class TestUserModel:
    """Test custom User model"""

    def test_create_user(self):
        """Test creating a basic user"""
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

        assert user.username == 'testuser'
        assert user.email == 'test@example.com'
        assert user.check_password('testpass123')
        assert user.is_active
        assert not user.is_staff

    def test_create_user_with_reddit_auth(self):
        """Test creating user with Reddit OAuth data"""
        user = User.objects.create(
            username='reddituser',
            email='reddit@example.com',
            reddit_id='reddit123',
            reddit_access_token='access_token',
            reddit_refresh_token='refresh_token',
            reddit_token_expires_at=timezone.now() + timedelta(hours=1)
        )

        assert user.reddit_id == 'reddit123'
        assert user.has_reddit_auth is True


@pytest.mark.django_db
class TestOAuthState:
    """Test OAuth state model"""

    def test_create_state(self):
        """Test creating OAuth state"""
        state = OAuthState.create_state()

        assert state.state
        assert len(state.state) > 20  # Should be reasonably long
        assert state.expires_at > timezone.now()
        assert not state.used

    def test_validate_state_success(self):
        """Test validating a valid state"""
        state = OAuthState.create_state()

        is_valid = OAuthState.validate_state(state.state)

        assert is_valid is True

        # State should be marked as used
        state.refresh_from_db()
        assert state.used is True

    def test_validate_state_already_used(self):
        """Test that used states are rejected"""
        state = OAuthState.create_state()

        # Use once
        OAuthState.validate_state(state.state)

        # Try to use again - should fail
        is_valid = OAuthState.validate_state(state.state)
        assert is_valid is False

    def test_validate_expired_state(self):
        """Test that expired states are rejected"""
        state = OAuthState.create_state()
        state.expires_at = timezone.now() - timedelta(minutes=1)
        state.save()

        is_valid = OAuthState.validate_state(state.state)
        assert is_valid is False

    def test_cleanup_expired_states(self):
        """Test cleanup of expired states"""
        # Create expired state
        expired_state = OAuthState.create_state()
        expired_state.expires_at = timezone.now() - timedelta(minutes=1)
        expired_state.save()

        # Create valid state
        valid_state = OAuthState.create_state()

        # Cleanup
        OAuthState.cleanup_expired()

        # Expired should be deleted, valid should remain
        assert not OAuthState.objects.filter(id=expired_state.id).exists()
        assert OAuthState.objects.filter(id=valid_state.id).exists()
```

### Running Tests

```bash
cd backend

# Run all tests
pytest

# Run with coverage report
pytest --cov

# Run specific test file
pytest authentication/test_authentication.py

# Run specific test class
pytest authentication/test_authentication.py::TestRedditOAuthFlow

# Run specific test
pytest authentication/test_authentication.py::TestRedditOAuthFlow::test_reddit_login_creates_state

# Run tests in parallel (faster)
pytest -n auto
```

---

## Frontend Testing (React + TypeScript)

### Do You Need Frontend Tests?

**Short Answer: Start with just E2E tests for critical flows**

**Why:**
- UI changes frequently in early stage
- Component tests break easily during redesigns
- E2E tests catch real user issues
- Less maintenance overhead

### Recommended Approach

**1. E2E Tests (Priority 1) - Use Playwright**
- Test critical user journeys
- Login flow, OAuth callback, token refresh
- Most bang for your buck

**2. Integration Tests (Priority 2) - Use React Testing Library**
- Test hooks like `useAuth()`
- Test API integration with mocked responses

**3. Component Tests (Priority 3) - Optional**
- Only for complex, stable components
- Skip for simple presentational components

### Setup E2E Testing with Playwright

**1. Install Playwright**

```bash
cd frontend

npm install -D @playwright/test
npx playwright install
```

**2. Create Playwright Config**

Create `frontend/playwright.config.ts`:
```typescript
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: 'html',

  use: {
    baseURL: 'http://localhost:8080',
    trace: 'on-first-retry',
  },

  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],

  webServer: {
    command: 'npm run dev',
    url: 'http://localhost:8080',
    reuseExistingServer: !process.env.CI,
  },
});
```

**3. Write Critical E2E Tests**

Create `frontend/e2e/auth.spec.ts`:
```typescript
import { test, expect } from '@playwright/test';

test.describe('Authentication Flow', () => {
  test('should show login button on homepage', async ({ page }) => {
    await page.goto('/');

    // Check for Connect Reddit button
    const loginButton = page.getByRole('button', { name: /connect reddit/i });
    await expect(loginButton).toBeVisible();
  });

  test('should redirect to Reddit on login click', async ({ page }) => {
    await page.goto('/');

    // Click Connect Reddit
    const loginButton = page.getByRole('button', { name: /connect reddit/i });
    await loginButton.click();

    // Should redirect to Reddit OAuth
    await page.waitForURL(/reddit\.com/);
    expect(page.url()).toContain('reddit.com');
    expect(page.url()).toContain('authorize');
  });

  test('should show dashboard after successful auth', async ({ page, context }) => {
    // Mock successful OAuth callback
    await context.addCookies([
      {
        name: 'access_token',
        value: 'mock_access_token',
        domain: 'localhost',
        path: '/',
      },
    ]);

    // Visit auth callback with tokens
    await page.goto('/auth/callback?access_token=test_token&refresh_token=test_refresh');

    // Should redirect to dashboard
    await expect(page).toHaveURL('/dashboard');

    // Should show user info
    await expect(page.getByText(/welcome/i)).toBeVisible();
  });

  test('should show logout button when authenticated', async ({ page, context }) => {
    // Set up authenticated state
    await context.addCookies([
      {
        name: 'access_token',
        value: 'mock_access_token',
        domain: 'localhost',
        path: '/',
      },
    ]);

    await page.goto('/dashboard');

    const logoutButton = page.getByRole('button', { name: /logout/i });
    await expect(logoutButton).toBeVisible();
  });

  test('should redirect to home on logout', async ({ page, context }) => {
    // Set up authenticated state
    await context.addCookies([
      {
        name: 'access_token',
        value: 'mock_access_token',
        domain: 'localhost',
        path: '/',
      },
    ]);

    await page.goto('/dashboard');

    // Click logout
    const logoutButton = page.getByRole('button', { name: /logout/i });
    await logoutButton.click();

    // Should redirect to home
    await expect(page).toHaveURL('/');
  });
});
```

Create `frontend/e2e/token-refresh.spec.ts`:
```typescript
import { test, expect } from '@playwright/test';

test.describe('Token Refresh', () => {
  test('should refresh token on 401 error', async ({ page, context }) => {
    // Mock API responses
    await page.route('**/api/auth/profile/', async (route) => {
      // First call: return 401
      if (route.request().headers()['authorization'] === 'Bearer expired_token') {
        await route.fulfill({
          status: 401,
          json: { detail: 'Token expired' },
        });
      }
    });

    await page.route('**/api/token/refresh/', async (route) => {
      // Token refresh succeeds
      await route.fulfill({
        status: 200,
        json: {
          access: 'new_access_token',
          refresh: 'new_refresh_token',
        },
      });
    });

    // Set expired token in localStorage
    await page.goto('/dashboard');
    await page.evaluate(() => {
      localStorage.setItem('access_token', 'expired_token');
      localStorage.setItem('refresh_token', 'valid_refresh_token');
    });

    // Make API call that triggers refresh
    await page.reload();

    // Check that new token was saved
    const newToken = await page.evaluate(() => localStorage.getItem('access_token'));
    expect(newToken).toBe('new_access_token');
  });
});
```

### Running E2E Tests

```bash
cd frontend

# Run all E2E tests
npx playwright test

# Run in headed mode (see browser)
npx playwright test --headed

# Run specific test file
npx playwright test e2e/auth.spec.ts

# Open test report
npx playwright show-report
```

---

## Test-Driven Development (TDD) Example

### When to Use TDD

Use TDD for:
- ✅ Complex business logic (e.g., token refresh race condition fix)
- ✅ Bug fixes (write test that reproduces bug, then fix)
- ✅ API endpoints with clear requirements

Skip TDD for:
- ❌ Experimental features (you're still figuring out requirements)
- ❌ UI components (iterate quickly on design first)

### Example: TDD for Reddit Token Refresh

**Step 1: Write failing test first**
```python
def test_refresh_reddit_token_updates_expiration(reddit_user):
    """Test that token refresh updates expiration time"""
    old_expiration = reddit_user.reddit_token_expires_at

    reddit_user.refresh_reddit_token()

    # Should have new expiration time
    assert reddit_user.reddit_token_expires_at > old_expiration
```

**Step 2: Run test - it fails** ❌

**Step 3: Implement minimum code to pass**
```python
def refresh_reddit_token(self):
    # ... existing refresh logic ...
    self.reddit_token_expires_at = timezone.now() + timedelta(seconds=expires_in)
    self.save(update_fields=['reddit_access_token', 'reddit_token_expires_at'])
```

**Step 4: Run test - it passes** ✅

**Step 5: Refactor if needed**

---

## Continuous Integration (CI)

### GitHub Actions Example

Create `.github/workflows/tests.yml`:
```yaml
name: Run Tests

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  backend-tests:
    runs-on: ubuntu-latest

    steps:
    - uses: actions/checkout@v3

    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'

    - name: Install dependencies
      run: |
        cd backend
        pip install -r requirements.txt

    - name: Run tests
      run: |
        cd backend
        pytest --cov --cov-report=xml

    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        file: ./backend/coverage.xml

  frontend-e2e:
    runs-on: ubuntu-latest

    steps:
    - uses: actions/checkout@v3

    - name: Set up Node
      uses: actions/setup-node@v3
      with:
        node-version: '18'

    - name: Install dependencies
      run: |
        cd frontend
        npm ci

    - name: Install Playwright
      run: |
        cd frontend
        npx playwright install --with-deps

    - name: Run E2E tests
      run: |
        cd frontend
        npx playwright test

    - name: Upload test results
      if: always()
      uses: actions/upload-artifact@v3
      with:
        name: playwright-report
        path: frontend/playwright-report/
```

---

## Pragmatic Testing Strategy

### Month 1-2 (MVP Phase)
- ✅ Backend: Auth flow + token refresh (critical path)
- ✅ E2E: Login and logout
- ❌ Skip: UI component tests, edge cases

### Month 3-4 (Post-Launch)
- ✅ Add tests for Reddit API integration
- ✅ Add tests for data integrity (saved posts)
- ✅ E2E tests for core user journeys

### Month 6+ (Growing)
- ✅ Increase coverage to 70%+
- ✅ Add integration tests for new features
- ✅ Performance and load testing

---

## Quick Wins

These tests take 30 minutes to write but catch 80% of bugs:

1. **Authentication test** - Users can login
2. **Token refresh test** - Sessions don't break
3. **Protected route test** - Unauthorized users blocked
4. **Reddit OAuth callback test** - New users can signup
5. **E2E login flow test** - Full flow works end-to-end

---

## Summary

### Backend (Django)
- **Framework**: pytest + pytest-django
- **Focus**: Authentication, token management, API endpoints
- **Priority**: Critical paths first (auth > features > edge cases)
- **Time**: 4-6 hours for initial setup + critical tests

### Frontend (React)
- **Framework**: Playwright for E2E
- **Focus**: User journeys (login, logout, token refresh)
- **Priority**: E2E > Integration > Components
- **Time**: 2-3 hours for critical E2E tests

### ROI Calculation
- Setup time: 6-8 hours total
- Time saved per bug caught: 1-3 hours
- Break-even: After catching 3-5 bugs
- Long-term: Ship faster, sleep better, fewer production fires

**Bottom Line:** Yes, you need tests for critical paths. No, you don't need 100% coverage. Start with authentication and token management - those bugs will hurt the most.
