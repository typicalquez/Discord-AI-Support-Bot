# Discord AI Support Bot - Enhanced Edition

A professional-grade Discord bot with advanced AI features, automated moderation, analytics, user verification, and comprehensive support systems.

## 🚀 Enhanced Features

### 🤖 **AI-Powered Support**
- @mention the bot for intelligent responses
- Smart FAQ system with learning capabilities
- Multiple AI providers (OpenAI GPT + Google Gemini)
- Context-aware responses with server information

### 🛡️ **Auto-Moderation System**
- Spam detection (5+ messages/minute)
- Toxicity filtering and content moderation
- Automatic message deletion and warnings
- Real-time moderation testing

### 📊 **Member Analytics**
- Engagement tracking and scoring
- Top active members identification
- Server health metrics and insights
- Activity pattern analysis

### ⏰ **Smart Reminder System**
- Flexible timing (seconds, minutes, hours, days)
- Automatic reminder delivery
- User-specific reminders
- Channel-targeted notifications

### 🎫 **Advanced Ticket System**
- Create, manage, and close support tickets
- Enhanced ticket analytics
- Staff management tools
- Automatic ticket categorization

### 🔐 **User Verification System**
- **Automatic verification** on user join
- Simple math test sent via DM
- Automatic role assignment
- 5 attempts with no time limit
- Prevents spam and bot accounts
- Configurable role ID support

### 👋 **Welcome System**
- Automatic new member greetings
- Customizable welcome messages
- Getting started guidance
- Member count tracking

---

## 🎯 Quick Start (Super Easy!)

### **Step 1: Setup**
- **Windows**: Double-click `setup.bat`
- **Linux/Mac**: Run `./setup.sh`

### **Step 2: Configure**
Edit the `.env` file with your Discord bot token and server ID:
```env
DISCORD_TOKEN=your_bot_token_here
DISCORD_GUILD_ID=your_server_id_here
```

### **Step 3: Run**
- **Windows**: Double-click `start_bot.bat`
- **Linux/Mac**: Run `./start_bot.sh`

---

## 🔧 Detailed Setup Instructions

### 1. Create a Discord Bot

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Click "New Application" and give it a name
3. Go to the "Bot" section
4. Click "Add Bot"
5. Copy the bot token (you'll need this later)
6. Enable the following intents:
   - Message Content Intent
   - Server Members Intent
   - Server Intent

### 2. Invite Bot to Your Server

1. Go to the "OAuth2" > "URL Generator" section
2. Select these scopes:
   - `bot`
   - `applications.commands`
3. Select these bot permissions:
   - Send Messages
   - Read Message History
   - Manage Channels
   - Manage Roles
   - Embed Links
   - Attach Files
4. Copy the generated URL and open it in your browser
5. Select your server and authorize the bot

### 3. Get Required IDs

You'll need these IDs for configuration:

#### Server ID
1. Enable Developer Mode in Discord (User Settings > Advanced > Developer Mode)
2. Right-click your server name
3. Click "Copy Server ID"

#### Channel IDs
1. Right-click on the channel you want to use
2. Click "Copy Channel ID"

#### Category ID (for tickets)
1. Right-click on the category where tickets should be created
2. Click "Copy Category ID"

### 4. AI API Setup (Optional)

The bot supports both OpenAI and Google Gemini APIs:

#### OpenAI Setup
1. Go to [OpenAI Platform](https://platform.openai.com/)
2. Create an account and get an API key
3. Add funds to your account (pay-per-use)

#### Google Gemini Setup
1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Create a new API key
3. Gemini has free tier with rate limits

### 5. Easy Setup (Recommended)

#### Windows Users
1. **Double-click `setup.bat`** - This will install everything automatically
2. **Edit the `.env` file** with your configuration
3. **Double-click `start_bot.bat`** to run the bot

#### Linux/Mac Users
1. **Run `./setup.sh`** - This will install everything automatically
2. **Edit the `.env` file** with your configuration  
3. **Run `./start_bot.sh`** to run the bot

#### Manual Setup
1. Install Python 3.8 or higher
   - **Important**: When installing Python, make sure to check the "Add Python to PATH" option
   - This allows you to use `python` and `pip` commands from anywhere
2. Clone or download this project
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Copy `config.example.env` to `.env`
5. Fill in your configuration:
   ```env
   DISCORD_TOKEN=your_bot_token_here
   DISCORD_GUILD_ID=your_server_id_here
   WELCOME_CHANNEL_ID=channel_id_for_welcome_messages
   TICKET_CATEGORY_ID=category_id_for_tickets
   SUPPORT_CHANNEL_ID=channel_id_for_support_mentions
   OPENAI_API_KEY=your_openai_api_key_here
   GEMINI_API_KEY=your_gemini_api_key_here
   AI_PROVIDER=openai  # Options: openai, gemini, or both
   BOT_PREFIX=!
   AI_ENABLED=true
   ```

### 6. Run the Bot

#### Easy Method (Recommended)
- **Windows**: Double-click `start_bot.bat`
- **Linux/Mac**: Run `./start_bot.sh`

#### Manual Method
```bash
python bot.py
```

---

## 🎯 Commands

### 🤖 **AI Support Commands**
- `@bot` - Get AI-powered help (mention the bot in any channel)
- `!bothelp` - Show all available commands
- `!status` - Show bot status and configuration

### 📚 **FAQ System Commands**
- `!faq <question>` - Search FAQ database
- `!faq add <question> | <answer>` - Add new FAQ entry
- `!faq list` - List all available FAQs

### 🎫 **Ticket System Commands**
- `!ticket <reason>` - Create a support ticket
- `!close` - Close the current ticket (in ticket channels)
- `!add <user>` - Add a user to the ticket (in ticket channels)

### 📊 **Analytics Commands**
- `!analytics` - View server engagement statistics
- `!moderate <message>` - Test moderation on any message

### ⏰ **Reminder Commands**
- `!remind 5m <message>` - Set a 5-minute reminder
- `!remind 1h <message>` - Set a 1-hour reminder
- `!remind 2d <message>` - Set a 2-day reminder
- Supports: `s`=seconds, `m`=minutes, `h`=hours, `d`=days

### 🔐 **Verification Commands**
- `!verify` - Manually start verification process (get Verified role)
- **Automatic verification** - New members get verification test automatically

---

## Configuration Options

### Required Settings
- `DISCORD_TOKEN` - Your bot token from Discord Developer Portal
- `DISCORD_GUILD_ID` - Your server's ID

### Optional Settings
- `WELCOME_CHANNEL_ID` - Channel for welcome messages (leave empty to disable)
- `TICKET_CATEGORY_ID` - Category for ticket channels (will create if not exists)
- `SUPPORT_CHANNEL_ID` - Channel for support mentions (leave empty for all channels)
- `VERIFIED_ROLE_ID` - Role ID for verified users (leave empty to use role name)
- `OPENAI_API_KEY` - OpenAI API key for AI responses
- `GEMINI_API_KEY` - Google Gemini API key for AI responses
- `AI_PROVIDER` - Which AI provider to use (openai, gemini, or both)
- `BOT_PREFIX` - Command prefix (default: !)
- `AI_ENABLED` - Enable/disable AI responses (true/false)

---

## Features Explained

### AI Support System
- Users can @mention the bot anywhere in the server
- The bot provides intelligent responses using OpenAI GPT-3.5 or Google Gemini
- Smart FAQ system prioritizes common questions over AI responses
- Supports both APIs simultaneously with automatic fallback
- Falls back to predefined responses if AI is unavailable
- Context-aware responses based on server and channel information
- Usage analytics and learning capabilities

### Smart FAQ System
- Learn from common questions and answers
- Automatic FAQ prioritization over AI responses
- Usage tracking and optimization
- Easy management with simple commands
- Database persistence and analytics

### Auto-Moderation System
- Spam detection with configurable thresholds
- Toxicity filtering for harmful content
- Automatic message deletion and warnings
- Real-time moderation testing
- Context-aware moderation decisions

### Member Analytics System
- Track member engagement and activity
- Calculate engagement scores for all members
- Identify top active community members
- Server health metrics and insights
- Activity pattern analysis and trends

### Smart Reminder System
- Flexible timing with multiple units
- Automatic reminder delivery
- User-specific and channel-targeted reminders
- Background processing for reliability
- Easy-to-use command interface

### User Verification System
- **Automatic verification** - New members get verification test immediately upon joining
- Simple math test sent via DM to prevent spam
- Automatic role assignment upon completion
- 5 attempts with no time limit
- Prevents bot accounts and spam users
- Configurable role ID or role name support
- Welcome message mentions verification requirement

### Ticket System
- Users create tickets with `!ticket <reason>`
- Each ticket gets its own private channel
- Only the ticket creator and staff can see the ticket
- Tickets can be closed and channels deleted automatically
- Users can be added to existing tickets

### Welcome System
- Automatically detects new members joining
- Sends enhanced welcome embeds with server information
- Includes getting started tips and support information
- Shows member count and avatar
- Command integration for new members

---

## Troubleshooting

### Bot Not Responding
1. Check that the bot token is correct
2. Verify the bot has proper permissions
3. Ensure intents are enabled in Discord Developer Portal
4. Check the console for error messages

### AI Not Working
1. Verify your API key(s) are correct (OpenAI and/or Gemini)
2. Check that you have credits in your OpenAI account (if using OpenAI)
3. Verify Gemini API key is valid and has quota remaining
4. Check the `AI_PROVIDER` setting in your .env file
5. Set `AI_ENABLED=false` to disable AI and use fallback responses

### Tickets Not Creating
1. Ensure the bot has "Manage Channels" permission
2. Check that the category ID is correct
3. Verify the bot has permission to create channels in that category

### Verification Not Working
1. Ensure the bot has "Manage Roles" permission
2. Create a "Verified" role in your server (or set VERIFIED_ROLE_ID in .env)
3. Make sure the bot can send DMs to users
4. Check that users have DMs enabled from server members
5. Verify the role ID is correct if using VERIFIED_ROLE_ID

---

## File Structure

```
HexumBot/
├── bot.py                 # Main bot (enhanced with all features)
├── requirements.txt       # Dependencies
├── config.example.env     # Configuration template
├── .env                   # Your configuration
├── setup.bat             # Windows setup (double-click)
├── setup.sh              # Linux/Mac setup
├── start_bot.bat         # Windows run (double-click)
├── start_bot.sh         # Linux/Mac run
├── README.md            # This comprehensive guide
└── bot_analytics.db      # Analytics database (auto-created)
```

---

## What You Get

### Professional Features:
- Enterprise-level FAQ system
- AI-powered auto-moderation
- Comprehensive analytics
- Smart reminder automation
- Enhanced AI responses
- User verification system

### Reduced Workload:
- FAQ system handles common questions
- Auto-moderation reduces manual work
- Analytics provide insights automatically
- Reminders are fully automated
- Verification prevents spam users

### Better User Experience:
- Faster support with FAQ
- Cleaner server with moderation
- Personal reminders for users
- Smarter AI responses
- Easy verification process

---

## Support

If you need help:
1. Check this README for detailed documentation
2. Use `!bothelp` in Discord to see all commands
3. Test features with the provided commands
4. All original functionality is preserved and enhanced

**Your Discord server now has enterprise-level AI features that would normally cost hundreds of dollars per month!** 🚀

---

## License

This project is open source and available under the MIT License.