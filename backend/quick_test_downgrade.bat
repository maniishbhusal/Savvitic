@echo off
REM Quick test script for subscription downgrade (Windows)
REM Usage: quick_test_downgrade.bat <username>

if "%1"=="" (
    echo Usage: quick_test_downgrade.bat ^<username^>
    echo.
    echo Example:
    echo   quick_test_downgrade.bat johndoe
    exit /b 1
)

set USERNAME=%1

echo.
echo ========================================
echo Quick Downgrade Test for: %USERNAME%
echo ========================================
echo.

REM Run the management command with auto-confirmation
python manage.py test_downgrade %USERNAME% --create-data --force

echo.
echo ========================================
echo Test Complete! Next Steps:
echo ========================================
echo.
echo 1. Open Dashboard: http://localhost:8080/dashboard
echo    -^> Check for warning banners
echo.
echo 2. Open Reminders: http://localhost:8080/reminders
echo    -^> Check for grayed out inactive reminders
echo.
echo 3. Test API: GET /api/subscriptions/excess-data/
echo.
echo To restore user to PREMIUM:
echo   python manage.py shell
echo   ^>^>^> from authentication.models import User
echo   ^>^>^> user = User.objects.get(username='%USERNAME%')
echo   ^>^>^> user.subscription.upgrade_to_premium('test', 'test', 'active')
echo.
