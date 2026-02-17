# 🚀 Complete Setup Guide - Advanced Integrations

## Option B: Advanced Integrations Setup

### 1. Gmail OAuth2 (Recommended over App Passwords)

**Why OAuth2?**
- More secure than app passwords
- Automatic token refresh
- Granular permissions
- Revocable access

**Setup Steps**:

1. **Google Cloud Console**
   - Go to [console.cloud.google.com](https://console.cloud.google.com/)
   - Create new project: "JARVIS"
   - Enable APIs:
     - Gmail API
     - Google Drive API

2. **Create OAuth2 Credentials**
   - APIs & Services → Credentials
   - Create OAuth 2.0 Client ID
   - Application type: **Desktop app**
   - Name: "JARVIS Desktop"
   - Download JSON

3. **Save Credentials**
   ```bash
   # Create data directory
   mkdir backend/data
   
   # Save downloaded file as:
   backend/data/gmail_credentials.json
   ```

4. **First Run**
   - Run JARVIS
   - Browser will open for authorization
   - Grant permissions
   - Token saved automatically to `backend/data/gmail_token.pickle`

**Usage**:
```python
from integrations.gmail_oauth import gmail_oauth

# Send email
gmail_oauth.send_email(
    to="someone@example.com",
    subject="Hello",
    body="Test email"
)

# Read emails
emails = gmail_oauth.read_emails(max_results=10)
```

---

### 2. Telegram Bot

**Setup Steps**:

1. **Create Bot**
   - Open Telegram
   - Message [@BotFather](https://t.me/botfather)
   - Send: `/newbot`
   - Choose name: "JARVIS Assistant"
   - Choose username: "your_jarvis_bot"
   - Copy the token

2. **Configure**
   ```env
   # Add to .env
   TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
   ```

3. **Start Bot**
   ```python
   from integrations.telegram_bot import telegram_bot
   await telegram_bot.start()
   ```

**Commands**:
- `/start` - Activate bot
- `/jarvis <query>` - Execute command
- `/status` - Check JARVIS status
- `/help` - Show help

**Usage**:
```python
# Send message
await telegram_bot.send_message(
    chat_id=123456789,
    text="Hello from JARVIS!"
)

# Send file
await telegram_bot.send_file(
    chat_id=123456789,
    file_path="report.pdf",
    caption="Monthly report"
)
```

---

### 3. Twitter/X API

**Setup Steps**:

1. **Developer Portal**
   - Go to [developer.twitter.com](https://developer.twitter.com/)
   - Apply for developer account
   - Create new app

2. **Get Credentials**
   - API Key & Secret
   - Access Token & Secret
   - Bearer Token

3. **Configure**
   ```env
   # Add to .env
   TWITTER_API_KEY=your_api_key
   TWITTER_API_SECRET=your_api_secret
   TWITTER_ACCESS_TOKEN=your_access_token
   TWITTER_ACCESS_SECRET=your_access_secret
   TWITTER_BEARER_TOKEN=your_bearer_token
   ```

**Usage**:
```python
from integrations.twitter_client import twitter_client

# Post tweet
twitter_client.post_tweet(
    text="Just deployed JARVIS v2.0! 🚀",
    image_path="screenshot.png"
)

# Get mentions
mentions = twitter_client.get_mentions()
```

---

### 4. LinkedIn Automation

**Setup Steps**:

1. **LinkedIn Developer**
   - Go to [linkedin.com/developers](https://www.linkedin.com/developers/)
   - Create app
   - Request permissions: w_member_social, r_liteprofile

2. **OAuth2 Flow**
   - Get authorization code
   - Exchange for access token

3. **Configure**
   ```env
   LINKEDIN_ACCESS_TOKEN=your_access_token
   ```

**Usage**:
```python
from integrations.linkedin_client import linkedin_client

# Post update
linkedin_client.post_update(
    text="Excited to share my latest project!",
    visibility="PUBLIC"
)
```

---

### 5. Notion Integration

**Setup Steps**:

1. **Create Integration**
   - Go to [notion.so/my-integrations](https://www.notion.so/my-integrations)
   - New integration
   - Name: "JARVIS"
   - Copy Internal Integration Token

2. **Share Database**
   - Open your Notion database
   - Click "..." → Add connections
   - Select "JARVIS"

3. **Configure**
   ```env
   NOTION_API_KEY=secret_your_token_here
   NOTION_DATABASE_ID=your_database_id
   ```

**Usage**:
```python
from integrations.notion_client import notion_client

# Add task
notion_client.add_task(
    database_id="your_db_id",
    title="Complete project",
    status="In Progress"
)

# Get tasks
tasks = notion_client.get_tasks(
    database_id="your_db_id",
    status="Not started"
)
```

---

## Complete .env Configuration

```env
# Core APIs
GROQ_API_KEY=your_groq_key
OPENWEATHER_API_KEY=your_weather_key
GITHUB_TOKEN=your_github_token
NEWS_API_KEY=your_news_key

# Database & Cache
DATABASE_URL=postgresql://jarvis:password@localhost:5432/jarvis
REDIS_URL=redis://localhost:6379/0

# Email (OAuth2 - credentials file separate)
EMAIL_ADDRESS=your@gmail.com

# Telegram
TELEGRAM_BOT_TOKEN=your_telegram_token

# Twitter/X
TWITTER_API_KEY=your_key
TWITTER_API_SECRET=your_secret
TWITTER_ACCESS_TOKEN=your_token
TWITTER_ACCESS_SECRET=your_secret
TWITTER_BEARER_TOKEN=your_bearer

# LinkedIn
LINKEDIN_ACCESS_TOKEN=your_token

# Notion
NOTION_API_KEY=secret_your_key
NOTION_DATABASE_ID=your_db_id

# Slack
SLACK_BOT_TOKEN=xoxb-your-token

# Discord
DISCORD_BOT_TOKEN=your_token

# Wake Word
PORCUPINE_ACCESS_KEY=your_picovoice_key
```

---

## Testing Integrations

```bash
# Install dependencies
pip install -r requirements.txt

# Test Gmail OAuth2
python -c "from integrations.gmail_oauth import gmail_oauth; print(gmail_oauth.authenticate())"

# Test Telegram
python -c "from integrations.telegram_bot import telegram_bot; import asyncio; asyncio.run(telegram_bot.start())"

# Test all integrations
pytest backend/tests/test_integrations.py -v
```

---

## Quick Start Commands

```bash
# 1. Install everything
pip install -r requirements.txt

# 2. Set up .env file
cp .env.example .env
# Edit .env with your credentials

# 3. Initialize database
python -c "from database.models import init_db; init_db()"

# 4. Start services
docker-compose up -d

# 5. Run JARVIS
cd backend
python main.py
```

---

## Troubleshooting

**Gmail OAuth2 not working?**
- Check credentials file exists
- Verify APIs are enabled
- Try deleting token.pickle and re-auth

**Telegram bot not responding?**
- Verify token is correct
- Check bot is started
- Ensure webhook is not set

**Twitter API errors?**
- Verify all 5 credentials
- Check API access level
- Ensure app permissions

---

**All integrations ready!** 🎉
