#!/bin/bash
echo "========================================"
echo "Starting Discord AI Support Bot"
echo "========================================"
echo

echo "Checking configuration..."
if [ ! -f .env ]; then
    echo "ERROR: .env file not found!"
    echo "Please run ./setup.sh first"
    exit 1
fi

echo "SUCCESS: Configuration found"
echo

echo "Starting bot..."
echo "Press Ctrl+C to stop the bot"
echo

python3 bot.py

echo
echo "Bot stopped."
