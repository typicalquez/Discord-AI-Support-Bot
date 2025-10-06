@echo off
echo ========================================
echo Starting Discord AI Support Bot
echo ========================================
echo.

echo Checking configuration...
if not exist .env (
    echo ERROR: .env file not found!
    echo Please run setup.bat first
    pause
    exit /b 1
)

echo SUCCESS: Configuration found
echo.

echo Starting bot...
echo Press Ctrl+C to stop the bot
echo.

python bot.py

echo.
echo Bot stopped.
pause
