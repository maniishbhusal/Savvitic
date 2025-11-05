# Testing Quick Start

## 5-Minute Setup

### Backend (Django)

**1. Install testing dependencies**
```bash
cd backend
pip install -r requirements-test.txt
```

**2. Run all tests**
```bash
pytest
```

**3. Run with coverage**
```bash
pytest --cov
```

**4. Run specific tests**
```bash
# Test authentication
pytest authentication/test_authentication.py

# Test Reddit tokens
pytest authentication/test_reddit_tokens.py

# Test models
pytest authentication/test_models.py

# Run specific test
pytest authentication/test_authentication.py::TestRedditOAuthFlow::test_reddit_login_creates_state
```

---

### Frontend (React)

**Coming Soon: E2E tests with Playwright**

To set up:
```bash
cd frontend
npm install -D @playwright/test
npx playwright install
```

---

## What Tests Are Included

### ✅ Backend Tests (Ready to Run)

**Authentication Tests** (`test_authentication.py`)
- Reddit OAuth login flow
- User profile access
- JWT token refresh
- State validation

**Reddit Token Tests** (`test_reddit_tokens.py`)
- Token expiration checking
- Token refresh logic
- Auto-refresh endpoints
- Token status API

**Model Tests** (`test_models.py`)
- User model creation
- OAuth state management
- State cleanup
- Model properties

---

## Expected Output

```bash
$ pytest

========================= test session starts =========================
platform linux -- Python 3.11.0, pytest-8.0.0
collected 25 items

authentication/test_authentication.py ........        [ 32%]
authentication/test_reddit_tokens.py ..........       [ 72%]
authentication/test_models.py .......                 [100%]

========================= 25 passed in 2.34s ==========================
```

---

## Quick Commands Cheat Sheet

```bash
# Run all tests
pytest

# Run with coverage report
pytest --cov --cov-report=html

# Run tests in parallel (faster)
pytest -n auto

# Run only failed tests from last run
pytest --lf

# Run tests matching a keyword
pytest -k "reddit"

# Verbose output
pytest -v

# Stop on first failure
pytest -x

# Show print statements
pytest -s
```

---

## Continuous Integration

Tests automatically run on:
- Every push to main/develop branches
- Every pull request
- See `.github/workflows/tests.yml` for CI config

---

## Need Help?

- **Full Guide**: See `TESTING_GUIDE.md` for comprehensive documentation
- **Token Management**: See `TOKEN_MANAGEMENT.md` for token system details
- **Project Docs**: See `CLAUDE.md` for architecture overview

---

## Next Steps

1. ✅ Run tests to verify everything works
2. ✅ Check coverage report: `open backend/htmlcov/index.html`
3. 📝 Add tests for new features you build
4. 🔄 Run tests before committing code

**Remember**: Tests catch bugs before your users do!
