@echo off
echo ========================================
echo Discord AI Support Bot - Easy Setup
echo ========================================
echo.

echo Installing dependencies...
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo SUCCESS: Dependencies installed!
echo.

echo Creating .env file...
if not exist .env (
    copy config.example.env .env
    echo SUCCESS: .env file created
) else (
    echo INFO: .env file already exists
)

echo.
echo ========================================
echo SETUP COMPLETE!
echo ========================================
echo.
echo Next steps:
echo 1. Edit the .env file with your configuration
echo 2. Run: start_bot.bat
echo.
echo Required configuration:
echo - DISCORD_TOKEN (your bot token)
echo - DISCORD_GUILD_ID (your server ID)
echo.
echo Optional configuration:
echo - AI API keys for enhanced features
echo - Channel IDs for specific features
echo.
pause
