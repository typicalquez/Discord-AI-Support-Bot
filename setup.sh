#!/bin/bash
echo "========================================"
echo "Discord AI Support Bot - Easy Setup"
echo "========================================"
echo

echo "Installing dependencies..."
python3 -m pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to install dependencies"
    exit 1
fi

echo
echo "SUCCESS: Dependencies installed!"
echo

echo "Creating .env file..."
if [ ! -f .env ]; then
    cp config.example.env .env
    echo "SUCCESS: .env file created"
else
    echo "INFO: .env file already exists"
fi

echo
echo "========================================"
echo "SETUP COMPLETE!"
echo "========================================"
echo
echo "Next steps:"
echo "1. Edit the .env file with your configuration"
echo "2. Run: ./start_bot.sh"
echo
echo "Required configuration:"
echo "- DISCORD_TOKEN (your bot token)"
echo "- DISCORD_GUILD_ID (your server ID)"
echo
echo "Optional configuration:"
echo "- AI API keys for enhanced features"
echo "- Channel IDs for specific features"
echo
