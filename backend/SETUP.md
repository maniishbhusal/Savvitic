# Savvitic Backend Setup Guide

## Prerequisites

1. **Python 3.12+** - Already installed
2. **Redis Server** - Required for Celery

## Installing Redis on Windows

### Option 1: Using WSL2 (Recommended)
```bash
# Install WSL2 if not already installed
wsl --install

# Inside WSL2
sudo apt update
sudo apt install redis-server
sudo service redis-server start

# Test Redis
redis-cli ping  # Should return PONG
```

### Option 2: Using Redis for Windows (Memurai)
1. Download Memurai from: https://www.memurai.com/
2. Install and start the service
3. Redis will run on `localhost:6379`

### Option 3: Using Docker
```bash
docker run -d -p 6379:6379 redis:alpine
```

## Backend Setup

1. **Install Dependencies**
```bash
cd backend
pip install -r requirements.txt
```

2. **Set up Environment Variables**
```bash
# Copy .env.example to .env
cp .env.example .env

# Edit .env and add your Reddit API credentials
```

3. **Run Migrations**
```bash
python manage.py migrate
```

4. **Create Superuser (Optional)**
```bash
python manage.py createsuperuser
```

5. **Test the Configuration**
```bash
# Check Django setup
python manage.py check

# Should show: System check identified no issues (0 silenced).
```

## Running the Development Environment

You'll need **3 terminal windows**:

### Terminal 1: Django Development Server
```bash
cd backend
python manage.py runserver
```
Server runs at: http://127.0.0.1:8000

### Terminal 2: Celery Worker (requires Redis)
```bash
cd backend
celery -A config worker --loglevel=info --pool=solo
```
Note: On Windows, use `--pool=solo` flag

### Terminal 3: Celery Beat Scheduler (optional, for periodic tasks)
```bash
cd backend
celery -A config beat --loglevel=info
```

## Testing Celery

Once Redis is running and Celery worker is started, test it:

```bash
# In Django shell
python manage.py shell

# Run this code:
>>> from config.celery import debug_task
>>> result = debug_task.delay()
>>> print(result)

# Check the Celery worker terminal - you should see the task execute
```

## Logs

Logs are stored in `backend/logs/`:
- `savvitic.log` - General application logs
- `celery.log` - Celery task logs
- `errors.log` - Error logs only

## Common Issues

### Issue: Celery can't connect to Redis
**Solution**: Make sure Redis server is running
```bash
# Test Redis connection
python -c "import redis; r = redis.Redis(host='localhost', port=6379, db=0); print('Redis connected:', r.ping())"
```

### Issue: Django Debug Toolbar not showing
**Solution**:
1. Make sure you're in DEBUG=True mode (development)
2. Access from `127.0.0.1` or `localhost`
3. Check that the toolbar appears at `http://127.0.0.1:8000/__debug__/`

### Issue: Import errors after installing packages
**Solution**: Make sure you're using the correct Python environment
```bash
which python  # Should point to your virtual environment if using one
pip list  # Verify all packages are installed
```

## Next Steps

Once Phase 1 is complete:
1. Proceed to Phase 2: Subscriptions & Usage Limits
2. All infrastructure is now ready for background tasks
3. Redis caching is configured for performance
4. Logging is set up for debugging

## API Documentation

- Swagger UI: http://127.0.0.1:8000/api/docs/
- Admin Panel: http://127.0.0.1:8000/admin/
