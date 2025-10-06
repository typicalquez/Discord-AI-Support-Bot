import discord
from discord.ext import commands, tasks
import os
import asyncio
import json
from datetime import datetime, timedelta
from dotenv import load_dotenv
import openai
import google.generativeai as genai
import logging
import random
import re
from collections import defaultdict, Counter
import sqlite3

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Bot configuration
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True
intents.reactions = True

bot = commands.Bot(command_prefix=os.getenv('BOT_PREFIX', '!'), intents=intents)

# Configuration
DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')
GUILD_ID = int(os.getenv('DISCORD_GUILD_ID', 0))
WELCOME_CHANNEL_ID = int(os.getenv('WELCOME_CHANNEL_ID', 0))
TICKET_CATEGORY_ID = int(os.getenv('TICKET_CATEGORY_ID', 0))
SUPPORT_CHANNEL_ID = int(os.getenv('SUPPORT_CHANNEL_ID', 0))
VERIFIED_ROLE_ID = int(os.getenv('VERIFIED_ROLE_ID', 0))
AI_ENABLED = os.getenv('AI_ENABLED', 'true').lower() == 'true'
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
AI_PROVIDER = os.getenv('AI_PROVIDER', 'openai').lower()

# Initialize AI APIs
if OPENAI_API_KEY and AI_ENABLED:
    openai.api_key = OPENAI_API_KEY

if GEMINI_API_KEY and AI_ENABLED:
    genai.configure(api_key=GEMINI_API_KEY)

# Store for tracking tickets
active_tickets = {}

# Analytics storage
member_activity = defaultdict(int)
message_analytics = defaultdict(int)
faq_database = {}
reminders = []

# Verification system
verification_tests = {}
VERIFIED_ROLE_NAME = "Verified"

# Initialize database
def init_database():
    """Initialize SQLite database for analytics"""
    conn = sqlite3.connect('bot_analytics.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS member_activity (
            user_id INTEGER,
            guild_id INTEGER,
            activity_type TEXT,
            timestamp DATETIME,
            data TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS message_analytics (
            message_id INTEGER,
            user_id INTEGER,
            channel_id INTEGER,
            content TEXT,
            timestamp DATETIME,
            sentiment TEXT,
            topic TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS faq_responses (
            question TEXT,
            answer TEXT,
            usage_count INTEGER,
            last_updated DATETIME
        )
    ''')
    
    conn.commit()
    conn.close()

class SmartFAQ:
    """Smart FAQ system with learning capabilities"""
    
    def __init__(self):
        self.faq_db = {}
        self.load_faq()
    
    def load_faq(self):
        """Load FAQ from database"""
        conn = sqlite3.connect('bot_analytics.db')
        cursor = conn.cursor()
        cursor.execute('SELECT question, answer, usage_count FROM faq_responses')
        for row in cursor.fetchall():
            self.faq_db[row[0].lower()] = {
                'answer': row[1],
                'usage_count': row[2]
            }
        conn.close()
    
    def add_faq(self, question, answer):
        """Add new FAQ entry"""
        self.faq_db[question.lower()] = {
            'answer': answer,
            'usage_count': 0
        }
        self.save_faq(question, answer)
    
    def save_faq(self, question, answer):
        """Save FAQ to database"""
        conn = sqlite3.connect('bot_analytics.db')
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO faq_responses (question, answer, usage_count, last_updated)
            VALUES (?, ?, ?, ?)
        ''', (question.lower(), answer, 0, datetime.now()))
        conn.commit()
        conn.close()
    
    def find_match(self, user_question):
        """Find best FAQ match using AI"""
        if not self.faq_db:
            return None
        
        # Simple keyword matching first
        user_words = set(user_question.lower().split())
        best_match = None
        best_score = 0
        
        for faq_question, faq_data in self.faq_db.items():
            faq_words = set(faq_question.split())
            common_words = user_words.intersection(faq_words)
            score = len(common_words) / len(user_words) if user_words else 0
            
            if score > best_score and score > 0.3:  # 30% word overlap threshold
                best_score = score
                best_match = faq_data
        
        return best_match

class AutoModerator:
    """AI-powered auto-moderation system"""
    
    def __init__(self):
        self.spam_threshold = 5  # messages per minute
        self.user_message_counts = defaultdict(list)
        self.toxicity_keywords = [
            'hate', 'stupid', 'idiot', 'dumb', 'kill', 'die', 'hate you'
        ]
    
    def check_spam(self, user_id, message):
        """Check for spam patterns"""
        now = datetime.now()
        self.user_message_counts[user_id].append(now)
        
        # Remove messages older than 1 minute
        self.user_message_counts[user_id] = [
            msg_time for msg_time in self.user_message_counts[user_id]
            if (now - msg_time).seconds < 60
        ]
        
        # Check if user is spamming
        if len(self.user_message_counts[user_id]) > self.spam_threshold:
            return True, "Spam detected: Too many messages in short time"
        
        return False, None
    
    def check_toxicity(self, message):
        """Check for toxic content"""
        message_lower = message.lower()
        
        for keyword in self.toxicity_keywords:
            if keyword in message_lower:
                return True, f"Potentially toxic content detected"
        
        return False, None
    
    async def moderate_message(self, message):
        """Main moderation check"""
        user_id = message.author.id
        content = message.content
        
        # Check spam
        is_spam, spam_reason = self.check_spam(user_id, content)
        if is_spam:
            await message.delete()
            await message.channel.send(f"⚠️ {message.author.mention} - {spam_reason}")
            return True
        
        # Check toxicity
        is_toxic, toxic_reason = self.check_toxicity(content)
        if is_toxic:
            await message.channel.send(f"⚠️ {message.author.mention} - {toxic_reason}")
            return True
        
        return False

class MemberAnalytics:
    """Advanced member analytics and engagement tracking"""
    
    def __init__(self):
        self.member_stats = defaultdict(lambda: {
            'messages': 0,
            'reactions': 0,
            'voice_time': 0,
            'last_active': None,
            'engagement_score': 0
        })
    
    def update_activity(self, user_id, activity_type, data=None):
        """Update member activity"""
        now = datetime.now()
        self.member_stats[user_id]['last_active'] = now
        
        if activity_type == 'message':
            self.member_stats[user_id]['messages'] += 1
        elif activity_type == 'reaction':
            self.member_stats[user_id]['reactions'] += 1
        
        # Calculate engagement score
        stats = self.member_stats[user_id]
        stats['engagement_score'] = (
            stats['messages'] * 1 +
            stats['reactions'] * 0.5 +
            stats['voice_time'] * 0.1
        )
    
    def get_top_members(self, limit=10):
        """Get most active members"""
        return sorted(
            self.member_stats.items(),
            key=lambda x: x[1]['engagement_score'],
            reverse=True
        )[:limit]
    
    def get_engagement_summary(self):
        """Get server engagement summary"""
        total_members = len(self.member_stats)
        active_members = sum(1 for stats in self.member_stats.values() 
                           if stats['engagement_score'] > 0)
        
        return {
            'total_tracked': total_members,
            'active_members': active_members,
            'engagement_rate': (active_members / total_members * 100) if total_members > 0 else 0
        }

async def send_verification_test(member):
    """Send verification test to new member"""
    try:
        # Generate verification test
        question = verification_system.generate_test(member.id)
        
        # Send DM to user
        embed = discord.Embed(
            title="🔐 Server Verification Required",
            description="Welcome to the server! To get full access and the Verified role, please answer this simple math question:",
            color=0x0099ff
        )
        embed.add_field(name="Question", value=question, inline=False)
        embed.add_field(name="Instructions", value="Reply to this DM with your answer (just the number)", inline=False)
        embed.add_field(name="Purpose", value="This verification helps prevent spam and bot accounts, ensuring a safe community for everyone.", inline=False)
        embed.set_footer(text="You have 5 attempts to complete this.")
        
        await member.send(embed=embed)
        logger.info(f"Sent verification test to new member: {member.display_name}")
        
    except discord.Forbidden:
        logger.warning(f"Could not send verification DM to {member.display_name} - DMs may be disabled")
    except Exception as e:
        logger.error(f"Error sending verification test: {e}")

class UserVerification:
    """User verification system with DM tests"""
    
    def __init__(self):
        self.verification_tests = {}
        self.verified_role_name = "Verified"
    
    def generate_test(self, user_id):
        """Generate a simple verification test"""
        import random
        import string
        
        # Generate a simple math problem
        num1 = random.randint(1, 20)
        num2 = random.randint(1, 20)
        operation = random.choice(['+', '-', '*'])
        
        if operation == '+':
            answer = num1 + num2
            question = f"What is {num1} + {num2}?"
        elif operation == '-':
            # Ensure positive result
            if num1 < num2:
                num1, num2 = num2, num1
            answer = num1 - num2
            question = f"What is {num1} - {num2}?"
        else:  # multiplication
            num1 = random.randint(1, 10)
            num2 = random.randint(1, 10)
            answer = num1 * num2
            question = f"What is {num1} × {num2}?"
        
        # Store the test
        self.verification_tests[user_id] = {
            'question': question,
            'answer': str(answer),
            'attempts': 0,
            'max_attempts': 5,
            'created': datetime.now()
        }
        
        return question
    
    def check_answer(self, user_id, user_answer):
        """Check if the user's answer is correct"""
        if user_id not in self.verification_tests:
            return False, "No active verification test found."
        
        test = self.verification_tests[user_id]
        test['attempts'] += 1
        
        if test['attempts'] > test['max_attempts']:
            del self.verification_tests[user_id]
            return False, "Too many attempts. Please start a new verification."
        
        if user_answer.strip() == test['answer']:
            del self.verification_tests[user_id]
            return True, "Correct! You have been verified."
        else:
            remaining = test['max_attempts'] - test['attempts']
            return False, f"Incorrect. You have {remaining} attempts remaining."
    
    def cleanup_expired_tests(self):
        """Remove tests that have exceeded max attempts"""
        expired_users = []
        
        for user_id, test in self.verification_tests.items():
            if test['attempts'] >= test['max_attempts']:
                expired_users.append(user_id)
        
        for user_id in expired_users:
            del self.verification_tests[user_id]

class SmartReminder:
    """AI-powered reminder system"""
    
    def __init__(self):
        self.reminders = []
    
    def add_reminder(self, user_id, channel_id, message, when, recurring=False):
        """Add a new reminder"""
        reminder = {
            'id': len(self.reminders) + 1,
            'user_id': user_id,
            'channel_id': channel_id,
            'message': message,
            'when': when,
            'recurring': recurring,
            'created': datetime.now()
        }
        self.reminders.append(reminder)
        return reminder['id']
    
    async def check_reminders(self):
        """Check and send due reminders"""
        now = datetime.now()
        due_reminders = [
            r for r in self.reminders 
            if r['when'] <= now and not r.get('sent', False)
        ]
        
        for reminder in due_reminders:
            try:
                channel = bot.get_channel(reminder['channel_id'])
                if channel:
                    embed = discord.Embed(
                        title="⏰ Reminder",
                        description=reminder['message'],
                        color=0xffa500
                    )
                    embed.set_footer(text=f"Reminder #{reminder['id']}")
                    await channel.send(f"<@{reminder['user_id']}>", embed=embed)
                    reminder['sent'] = True
            except Exception as e:
                logger.error(f"Error sending reminder: {e}")

# Initialize systems
init_database()
smart_faq = SmartFAQ()
auto_moderator = AutoModerator()
analytics = MemberAnalytics()
reminder_system = SmartReminder()
verification_system = UserVerification()

class EnhancedAIHelper:
    """Enhanced AI helper with advanced features"""
    
    def __init__(self):
        self.openai_enabled = AI_ENABLED and OPENAI_API_KEY is not None
        self.gemini_enabled = AI_ENABLED and GEMINI_API_KEY is not None
        self.enabled = self.openai_enabled or self.gemini_enabled
        
        # Initialize Gemini model if available
        if self.gemini_enabled:
            try:
                self.gemini_model = genai.GenerativeModel('gemini-2.5-flash')
            except Exception as e:
                logger.error(f"Failed to initialize Gemini model: {e}")
                self.gemini_enabled = False
        
    def _get_provider(self):
        """Determine which AI provider to use"""
        if AI_PROVIDER == 'both' and self.openai_enabled and self.gemini_enabled:
            return random.choice(['openai', 'gemini'])
        elif AI_PROVIDER == 'gemini' and self.gemini_enabled:
            return 'gemini'
        elif AI_PROVIDER == 'openai' and self.openai_enabled:
            return 'openai'
        elif self.gemini_enabled:
            return 'gemini'
        elif self.openai_enabled:
            return 'openai'
        else:
            return None
    
    async def get_response(self, user_message, context="", user_id=None):
        """Get AI response with enhanced features"""
        if not self.enabled:
            return self.get_fallback_response(user_message)
        
        # Check FAQ first
        faq_match = smart_faq.find_match(user_message)
        if faq_match:
            # Update usage count
            conn = sqlite3.connect('bot_analytics.db')
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE faq_responses SET usage_count = usage_count + 1 
                WHERE question = ?
            ''', (user_message.lower(),))
            conn.commit()
            conn.close()
            
            return f"📚 **FAQ Answer:** {faq_match['answer']}"
        
        provider = self._get_provider()
        if not provider:
            return self.get_fallback_response(user_message)
        
        try:
            if provider == 'openai':
                return await self._get_openai_response(user_message, context)
            elif provider == 'gemini':
                return await self._get_gemini_response(user_message, context)
        except Exception as e:
            logger.error(f"AI API error with {provider}: {e}")
            # Try fallback to other provider if available
            if provider == 'openai' and self.gemini_enabled:
                try:
                    return await self._get_gemini_response(user_message, context)
                except Exception as e2:
                    logger.error(f"Gemini fallback also failed: {e2}")
            elif provider == 'gemini' and self.openai_enabled:
                try:
                    return await self._get_openai_response(user_message, context)
                except Exception as e2:
                    logger.error(f"OpenAI fallback also failed: {e2}")
            
            return self.get_fallback_response(user_message)
    
    async def _get_openai_response(self, user_message, context=""):
        """Get response from OpenAI GPT"""
        from openai import AsyncOpenAI
        
        client = AsyncOpenAI(api_key=OPENAI_API_KEY)
        
        prompt = f"""You are an advanced Discord server support bot with these capabilities:
        - Answer questions intelligently
        - Provide helpful support
        - Be friendly and professional
        - Keep responses under 500 characters
        
        User question: "{user_message}"
        Context: {context}
        
        Provide a helpful, concise response."""
        
        response = await client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a helpful Discord support bot."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=200,
            temperature=0.7
        )
        
        return response.choices[0].message.content.strip()
    
    async def _get_gemini_response(self, user_message, context=""):
        """Get response from Google Gemini"""
        prompt = f"""You are an advanced Discord server support bot. Answer this question: "{user_message}"
        
        Context: {context}
        
        Provide a helpful, concise response under 500 characters."""
        
        # Run Gemini in a thread since it's not async
        import asyncio
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None, 
            lambda: self.gemini_model.generate_content(prompt)
        )
        
        return response.text.strip()
    
    def get_fallback_response(self, user_message):
        """Enhanced fallback responses"""
        responses = [
            "Thanks for reaching out! I'm here to help. Could you provide more details about your question?",
            "I understand you need assistance. Let me know more about what you're looking for help with!",
            "Hi there! I'm the support bot. What can I help you with today?",
            "I'm here to help! Please describe your question in more detail.",
            "That's an interesting question! Could you provide more context so I can help you better?"
        ]
        return responses[len(user_message) % len(responses)]

# Initialize enhanced AI helper
ai_helper = EnhancedAIHelper()

@bot.event
async def on_ready():
    """Bot startup event"""
    logger.info(f'{bot.user} has connected to Discord!')
    logger.info(f'Guild ID: {GUILD_ID}')
    logger.info(f'AI Enabled: {ai_helper.enabled}')
    
    # Start background tasks
    check_reminders.start()
    analytics_cleanup.start()
    verification_cleanup.start()
    
    # Set bot status
    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching, 
            name="for support requests & moderating"
        )
    )

@bot.event
async def on_member_join(member):
    """Enhanced welcome system"""
    if WELCOME_CHANNEL_ID:
        try:
            welcome_channel = bot.get_channel(WELCOME_CHANNEL_ID)
            if welcome_channel:
                embed = discord.Embed(
                    title="🎉 Welcome to the Server!",
                    description=f"Welcome {member.mention}! We're glad to have you here.",
                    color=0x00ff00
                )
                embed.add_field(
                    name="Getting Started",
                    value="• Check out the rules in #rules\n• Introduce yourself in #general\n• Need help? Just @mention me!",
                    inline=False
                )
                embed.add_field(
                    name="🔐 Verification Required",
                    value="I've sent you a verification test in DMs. Please complete it to get full access to the server!",
                    inline=False
                )
                embed.add_field(
                    name="Quick Commands",
                    value="• `!bothelp` - Show all commands\n• `!faq` - Common questions\n• `!analytics` - Server stats",
                    inline=False
                )
                embed.set_thumbnail(url=member.avatar.url if member.avatar else member.default_avatar.url)
                embed.set_footer(text=f"Member #{member.guild.member_count}")
                
                await welcome_channel.send(embed=embed)
                logger.info(f"Welcomed new member: {member.display_name}")
                
                # Automatically send verification test
                await send_verification_test(member)
                
        except Exception as e:
            logger.error(f"Error sending welcome message: {e}")

@bot.event
async def on_message(message):
    """Enhanced message handling with moderation and analytics"""
    # Don't respond to bot messages
    if message.author.bot:
        return
    
    # Update analytics
    analytics.update_activity(message.author.id, 'message')
    
    # Auto-moderation
    if await auto_moderator.moderate_message(message):
        return
    
    # Check if bot is mentioned
    if bot.user.mentioned_in(message):
        try:
            # Get the user's question (remove mention)
            user_content = message.content
            for mention in message.mentions:
                user_content = user_content.replace(f'<@{mention.id}>', '').replace(f'<@!{mention.id}>', '')
            user_content = user_content.strip()
            
            if not user_content:
                await message.reply("Hi! I'm here to help. What can I assist you with?")
                return
            
            # Get AI response
            context = f"Server: {message.guild.name}, Channel: {message.channel.name}"
            response = await ai_helper.get_response(user_content, context, message.author.id)
            
            # Create embed response
            embed = discord.Embed(
                title="🤖 AI Support Assistant",
                description=response,
                color=0x0099ff
            )
            embed.set_footer(text="Need more help? Create a ticket or contact staff!")
            
            await message.reply(embed=embed)
            logger.info(f"Responded to mention from {message.author.display_name}")
            
        except Exception as e:
            logger.error(f"Error handling mention: {e}")
            await message.reply("Sorry, I encountered an error. Please try again or contact staff.")
    
    # Process other commands
    await bot.process_commands(message)

# Background tasks
@tasks.loop(minutes=1)
async def check_reminders():
    """Check and send due reminders"""
    await reminder_system.check_reminders()

@tasks.loop(hours=1)
async def analytics_cleanup():
    """Clean up old analytics data"""
    # This would clean up old data to prevent database bloat
    pass

@tasks.loop(minutes=10)
async def verification_cleanup():
    """Clean up verification tests that exceeded max attempts"""
    verification_system.cleanup_expired_tests()

# Enhanced Commands
@bot.command(name='faq')
async def faq_command(ctx, *, question=None):
    """FAQ system commands"""
    if not question:
        # Show FAQ list
        embed = discord.Embed(
            title="📚 FAQ System",
            description="Available FAQ commands:",
            color=0x0099ff
        )
        embed.add_field(
            name="Usage",
            value="• `!faq <question>` - Search FAQ\n• `!faq add <question> | <answer>` - Add FAQ\n• `!faq list` - List all FAQs",
            inline=False
        )
        await ctx.send(embed=embed)
        return
    
    if question.lower() == 'list':
        # List all FAQs
        if not smart_faq.faq_db:
            await ctx.send("No FAQs available yet.")
            return
        
        embed = discord.Embed(title="📚 Available FAQs", color=0x0099ff)
        for i, (q, data) in enumerate(smart_faq.faq_db.items(), 1):
            embed.add_field(
                name=f"{i}. {q}",
                value=data['answer'][:100] + "..." if len(data['answer']) > 100 else data['answer'],
                inline=False
            )
        await ctx.send(embed=embed)
        return
    
    if '|' in question:
        # Add new FAQ
        parts = question.split('|', 1)
        if len(parts) == 2:
            q = parts[0].strip()
            a = parts[1].strip()
            smart_faq.add_faq(q, a)
            await ctx.send(f"✅ Added FAQ: **{q}**")
        else:
            await ctx.send("❌ Use format: `!faq add <question> | <answer>`")
        return
    
    # Search FAQ
    faq_match = smart_faq.find_match(question)
    if faq_match:
        embed = discord.Embed(
            title="📚 FAQ Answer",
            description=faq_match['answer'],
            color=0x00ff00
        )
        embed.set_footer(text=f"Usage count: {faq_match['usage_count']}")
        await ctx.send(embed=embed)
    else:
        await ctx.send("❌ No FAQ found for that question. Try `!faq add <question> | <answer>` to add it.")

@bot.command(name='analytics')
async def analytics_command(ctx):
    """Show server analytics"""
    summary = analytics.get_engagement_summary()
    top_members = analytics.get_top_members(5)
    
    embed = discord.Embed(
        title="📊 Server Analytics",
        color=0x00ff00
    )
    
    embed.add_field(
        name="Engagement Summary",
        value=f"**Active Members:** {summary['active_members']}\n"
              f"**Total Tracked:** {summary['total_tracked']}\n"
              f"**Engagement Rate:** {summary['engagement_rate']:.1f}%",
        inline=False
    )
    
    if top_members:
        top_list = "\n".join([
            f"{i+1}. <@{user_id}> - {stats['engagement_score']:.1f} points"
            for i, (user_id, stats) in enumerate(top_members)
        ])
        embed.add_field(
            name="Top Active Members",
            value=top_list,
            inline=False
        )
    
    await ctx.send(embed=embed)

@bot.command(name='remind')
async def remind_command(ctx, time_str, *, message):
    """Set a reminder"""
    try:
        # Parse time (simple format: "5m", "1h", "30s")
        time_match = re.match(r'(\d+)([smhd])', time_str.lower())
        if not time_match:
            await ctx.send("❌ Use format: `!remind 5m <message>` (s=seconds, m=minutes, h=hours, d=days)")
            return
        
        amount = int(time_match.group(1))
        unit = time_match.group(2)
        
        now = datetime.now()
        if unit == 's':
            when = now + timedelta(seconds=amount)
        elif unit == 'm':
            when = now + timedelta(minutes=amount)
        elif unit == 'h':
            when = now + timedelta(hours=amount)
        elif unit == 'd':
            when = now + timedelta(days=amount)
        
        reminder_id = reminder_system.add_reminder(
            ctx.author.id,
            ctx.channel.id,
            message,
            when
        )
        
        embed = discord.Embed(
            title="⏰ Reminder Set",
            description=f"**Message:** {message}\n**When:** {when.strftime('%Y-%m-%d %H:%M:%S')}",
            color=0xffa500
        )
        embed.set_footer(text=f"Reminder ID: {reminder_id}")
        
        await ctx.send(embed=embed)
        
    except Exception as e:
        await ctx.send(f"❌ Error setting reminder: {e}")

@bot.command(name='moderate')
@commands.has_permissions(manage_messages=True)
async def moderate_command(ctx, *, message):
    """Test moderation on a message"""
    # Simulate moderation check
    is_toxic, reason = auto_moderator.check_toxicity(message)
    is_spam, spam_reason = auto_moderator.check_spam(ctx.author.id, message)
    
    embed = discord.Embed(title="🛡️ Moderation Check", color=0xff0000 if (is_toxic or is_spam) else 0x00ff00)
    
    if is_toxic:
        embed.add_field(name="⚠️ Toxicity", value=reason, inline=False)
    if is_spam:
        embed.add_field(name="⚠️ Spam", value=spam_reason, inline=False)
    if not (is_toxic or is_spam):
        embed.add_field(name="✅ Clean", value="Message passed moderation checks", inline=False)
    
    await ctx.send(embed=embed)

@bot.command(name='debug_roles')
@commands.has_permissions(administrator=True)
async def debug_roles_command(ctx):
    """Debug command to check roles and configuration"""
    embed = discord.Embed(title="🔍 Role Debug Information", color=0x0099ff)
    
    # Show configured role ID
    embed.add_field(name="Configured Role ID", value=f"`{VERIFIED_ROLE_ID}`", inline=False)
    
    # Try to find role by ID
    role_by_id = ctx.guild.get_role(VERIFIED_ROLE_ID) if VERIFIED_ROLE_ID else None
    embed.add_field(name="Role by ID", value=f"`{role_by_id.name if role_by_id else 'Not found'}`", inline=False)
    
    # Try to find role by name
    role_by_name = discord.utils.get(ctx.guild.roles, name=VERIFIED_ROLE_NAME)
    embed.add_field(name="Role by Name", value=f"`{role_by_name.name if role_by_name else 'Not found'}`", inline=False)
    
    # List all roles
    all_roles = [f"{role.name} (ID: {role.id})" for role in ctx.guild.roles[:10]]
    embed.add_field(name="Available Roles (first 10)", value="\n".join(all_roles), inline=False)
    
    await ctx.send(embed=embed)

@bot.command(name='verify')
async def verify_command(ctx):
    """Start user verification process"""
    try:
        user = ctx.author
        
        # Check if user already has verified role
        verified_role = None
        if VERIFIED_ROLE_ID:
            verified_role = ctx.guild.get_role(VERIFIED_ROLE_ID)
        
        if not verified_role:
            verified_role = discord.utils.get(ctx.guild.roles, name=VERIFIED_ROLE_NAME)
        
        if verified_role and verified_role in user.roles:
            await ctx.send("✅ You are already verified!")
            return
        
        # Generate verification test
        question = verification_system.generate_test(user.id)
        
        # Send DM to user
        embed = discord.Embed(
            title="🔐 User Verification",
            description="To get the Verified role, please answer this simple math question:",
            color=0x0099ff
        )
        embed.add_field(name="Question", value=question, inline=False)
        embed.add_field(name="Instructions", value="Reply to this DM with your answer (just the number)", inline=False)
        embed.set_footer(text="You have 5 attempts to complete this.")
        
        try:
            await user.send(embed=embed)
            await ctx.send(f"📩 I've sent you a verification test in DMs, {user.mention}!")
        except discord.Forbidden:
            await ctx.send(f"❌ I can't send you a DM, {user.mention}. Please enable DMs from server members and try again.")
        
    except Exception as e:
        logger.error(f"Error in verification command: {e}")
        await ctx.send("❌ An error occurred during verification. Please try again.")

@bot.event
async def on_message(message):
    """Enhanced message handling with moderation, analytics, and verification"""
    # Don't respond to bot messages
    if message.author.bot:
        return
    
    # Handle DM verification
    if isinstance(message.channel, discord.DMChannel):
        user_id = message.author.id
        if user_id in verification_system.verification_tests:
            is_correct, response = verification_system.check_answer(user_id, message.content)
            
            if is_correct:
                # Find the user's server and give them the verified role
                for guild in bot.guilds:
                    member = guild.get_member(user_id)
                    if member:
                        # Try to get role by ID first, then by name
                        verified_role = None
                        if VERIFIED_ROLE_ID:
                            verified_role = guild.get_role(VERIFIED_ROLE_ID)
                            logger.info(f"Looking for role ID {VERIFIED_ROLE_ID} in guild {guild.name}")
                            if verified_role:
                                logger.info(f"Found role by ID: {verified_role.name}")
                            else:
                                logger.warning(f"Role ID {VERIFIED_ROLE_ID} not found in guild {guild.name}")
                        
                        if not verified_role:
                            verified_role = discord.utils.get(guild.roles, name=VERIFIED_ROLE_NAME)
                            logger.info(f"Looking for role by name '{VERIFIED_ROLE_NAME}' in guild {guild.name}")
                            if verified_role:
                                logger.info(f"Found role by name: {verified_role.name}")
                            else:
                                logger.warning(f"Role name '{VERIFIED_ROLE_NAME}' not found in guild {guild.name}")
                        
                        if verified_role:
                            try:
                                await member.add_roles(verified_role)
                                await message.channel.send("🎉 **Verification Successful!** You now have the Verified role!")
                                logger.info(f"User {member.display_name} verified successfully with role {verified_role.name}")
                            except discord.Forbidden:
                                await message.channel.send("❌ I don't have permission to assign roles. Please contact a server administrator.")
                                logger.error(f"Forbidden: Cannot assign role {verified_role.name} to {member.display_name}")
                            except Exception as e:
                                logger.error(f"Error assigning verified role: {e}")
                                await message.channel.send("❌ An error occurred while assigning the role. Please contact a server administrator.")
                        else:
                            # List all available roles for debugging
                            role_names = [role.name for role in guild.roles]
                            logger.error(f"Verified role not found. Available roles: {role_names}")
                            await message.channel.send(f"❌ The Verified role doesn't exist in this server. Available roles: {', '.join(role_names[:10])}...")
                        break
            else:
                await message.channel.send(f"❌ {response}")
            return
    
    # Update analytics
    analytics.update_activity(message.author.id, 'message')
    
    # Auto-moderation
    if await auto_moderator.moderate_message(message):
        return
    
    # Check if bot is mentioned
    if bot.user.mentioned_in(message):
        try:
            # Get the user's question (remove mention)
            user_content = message.content
            for mention in message.mentions:
                user_content = user_content.replace(f'<@{mention.id}>', '').replace(f'<@!{mention.id}>', '')
            user_content = user_content.strip()
            
            if not user_content:
                await message.reply("Hi! I'm here to help. What can I assist you with?")
                return
            
            # Get AI response
            context = f"Server: {message.guild.name}, Channel: {message.channel.name}"
            response = await ai_helper.get_response(user_content, context, message.author.id)
            
            # Create embed response
            embed = discord.Embed(
                title="🤖 AI Support Assistant",
                description=response,
                color=0x0099ff
            )
            embed.set_footer(text="Need more help? Create a ticket or contact staff!")
            
            await message.reply(embed=embed)
            logger.info(f"Responded to mention from {message.author.display_name}")
            
        except Exception as e:
            logger.error(f"Error handling mention: {e}")
            await message.reply("Sorry, I encountered an error. Please try again or contact staff.")
    
    # Process other commands
    await bot.process_commands(message)

# Keep existing commands from original bot
@bot.command(name='ticket')
async def create_ticket(ctx, *, reason="General Support"):
    """Create a support ticket"""
    try:
        guild = ctx.guild
        
        # Check if ticket category exists
        ticket_category = None
        if TICKET_CATEGORY_ID:
            ticket_category = discord.utils.get(guild.categories, id=TICKET_CATEGORY_ID)
        
        if not ticket_category:
            # Create category if it doesn't exist
            ticket_category = await guild.create_category(
                name="🎫 Support Tickets",
                position=0
            )
        
        # Create ticket channel
        ticket_name = f"ticket-{ctx.author.name.lower()}"
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            ctx.author: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        
        ticket_channel = await guild.create_text_channel(
            name=ticket_name,
            category=ticket_category,
            overwrites=overwrites,
            topic=f"Support ticket for {ctx.author.display_name} - {reason}"
        )
        
        # Store ticket info
        active_tickets[ticket_channel.id] = {
            'user': ctx.author.id,
            'created': datetime.now(),
            'reason': reason
        }
        
        # Send ticket message
        embed = discord.Embed(
            title="🎫 Support Ticket Created",
            description=f"Ticket created for {ctx.author.mention}",
            color=0x00ff00
        )
        embed.add_field(name="Reason", value=reason, inline=False)
        embed.add_field(name="Status", value="Open", inline=True)
        embed.add_field(name="Created", value=f"<t:{int(datetime.now().timestamp())}:R>", inline=True)
        embed.add_field(
            name="Commands", 
            value="`!close` - Close this ticket\n`!add <user>` - Add user to ticket", 
            inline=False
        )
        
        await ticket_channel.send(embed=embed)
        await ctx.send(f"✅ Ticket created: {ticket_channel.mention}", delete_after=10)
        
        logger.info(f"Created ticket for {ctx.author.display_name}: {reason}")
        
    except Exception as e:
        logger.error(f"Error creating ticket: {e}")
        await ctx.send("❌ Error creating ticket. Please try again or contact staff.")

@bot.command(name='close')
async def close_ticket(ctx):
    """Close a support ticket"""
    try:
        if ctx.channel.id in active_tickets:
            ticket_info = active_tickets[ctx.channel.id]
            
            # Create summary
            embed = discord.Embed(
                title="🎫 Ticket Closed",
                description=f"Ticket closed by {ctx.author.mention}",
                color=0xff0000
            )
            embed.add_field(name="Original User", value=f"<@{ticket_info['user']}>", inline=True)
            embed.add_field(name="Reason", value=ticket_info['reason'], inline=True)
            embed.add_field(name="Duration", value=f"<t:{int(ticket_info['created'].timestamp())}:R>", inline=True)
            
            await ctx.send(embed=embed)
            
            # Remove from active tickets
            del active_tickets[ctx.channel.id]
            
            # Delete channel after delay
            await asyncio.sleep(5)
            await ctx.channel.delete()
            
            logger.info(f"Closed ticket for user {ticket_info['user']}")
        else:
            await ctx.send("❌ This doesn't appear to be a valid ticket channel.")
            
    except Exception as e:
        logger.error(f"Error closing ticket: {e}")
        await ctx.send("❌ Error closing ticket.")

@bot.command(name='add')
async def add_user_to_ticket(ctx, member: discord.Member):
    """Add a user to the current ticket"""
    try:
        if ctx.channel.id in active_tickets:
            await ctx.channel.set_permissions(
                member, 
                read_messages=True, 
                send_messages=True
            )
            await ctx.send(f"✅ Added {member.mention} to this ticket.")
            logger.info(f"Added {member.display_name} to ticket {ctx.channel.name}")
        else:
            await ctx.send("❌ This doesn't appear to be a valid ticket channel.")
            
    except Exception as e:
        logger.error(f"Error adding user to ticket: {e}")
        await ctx.send("❌ Error adding user to ticket.")

@bot.command(name='bothelp')
async def help_command(ctx):
    """Show help information"""
    embed = discord.Embed(
        title="🤖 Enhanced Support Bot Commands",
        description="Here are the available commands:",
        color=0x0099ff
    )
    
    embed.add_field(
        name="🤖 AI Support",
        value="• @mention me for AI-powered help\n• `!faq <question>` - Search FAQ\n• `!faq add <q> | <a>` - Add FAQ",
        inline=False
    )
    
    embed.add_field(
        name="🎫 Ticket System",
        value="• `!ticket <reason>` - Create support ticket\n• `!close` - Close current ticket\n• `!add <user>` - Add user to ticket",
        inline=False
    )
    
    embed.add_field(
        name="📊 Analytics & Tools",
        value="• `!analytics` - Server engagement stats\n• `!remind <time> <message>` - Set reminder\n• `!moderate <message>` - Test moderation",
        inline=False
    )
    
    embed.add_field(
        name="🔐 User Verification",
        value="• `!verify` - Get verified role (DM test required)",
        inline=False
    )
    
    embed.set_footer(text="Need more help? Contact a staff member!")
    
    await ctx.send(embed=embed)

@bot.command(name='status')
async def bot_status(ctx):
    """Show bot status and configuration"""
    embed = discord.Embed(
        title="🤖 Enhanced Bot Status",
        color=0x00ff00
    )
    
    embed.add_field(name="AI Enabled", value="✅ Yes" if ai_helper.enabled else "❌ No", inline=True)
    embed.add_field(name="Active Tickets", value=str(len(active_tickets)), inline=True)
    embed.add_field(name="Server", value=ctx.guild.name, inline=True)
    
    if ai_helper.enabled:
        providers = []
        if ai_helper.openai_enabled:
            providers.append("OpenAI GPT-3.5")
        if ai_helper.gemini_enabled:
            providers.append("Google Gemini")
        
        if providers:
            embed.add_field(name="AI Providers", value=" + ".join(providers), inline=True)
            embed.add_field(name="Current Mode", value=AI_PROVIDER.title(), inline=True)
    
    # Add new features status
    embed.add_field(name="Enhanced Features", value="✅ FAQ System\n✅ Auto-Moderation\n✅ Analytics\n✅ Reminders", inline=False)
    
    await ctx.send(embed=embed)

# Error handlers
@bot.event
async def on_command_error(ctx, error):
    """Handle command errors"""
    if isinstance(error, commands.CommandNotFound):
        return
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"❌ Missing required argument: {error.param}")
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ You don't have permission to use this command.")
    else:
        logger.error(f"Command error: {error}")
        await ctx.send("❌ An error occurred while processing the command.")

def main():
    """Main function to run the enhanced bot"""
    if not DISCORD_TOKEN:
        logger.error("DISCORD_TOKEN not found in environment variables!")
        return
    
    if not GUILD_ID:
        logger.warning("DISCORD_GUILD_ID not set. Bot will work in all servers.")
    
    try:
        bot.run(DISCORD_TOKEN)
    except Exception as e:
        logger.error(f"Failed to start bot: {e}")

if __name__ == "__main__":
    main()

