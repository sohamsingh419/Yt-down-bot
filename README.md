# YouTube Video Downloader Telegram Bot

A simple Telegram bot that downloads YouTube videos and sends them directly to your chat.

## Features

- Download any public YouTube video
- Simple: just paste the link
- Fast & reliable using yt-dlp
- Auto-cleanup after sending

## Setup

### 1. Get Bot Token
1. Open [@BotFather](https://t.me/BotFather) on Telegram
2. Send `/newbot` and follow instructions
3. Copy the bot token

### 2. Deploy on Render

1. **Create a new Web Service** on [Render](https://render.com)
2. **Connect your GitHub repo** or upload these files
3. **Set Environment Variable:**
   - Key: `BOT_TOKEN`
   - Value: Your token from BotFather
4. **Deploy!**

### Alternative: Run Locally

```bash
# Install dependencies
pip install -r requirements.txt

# Set token
export BOT_TOKEN="your_bot_token_here"

# Run
python bot.py
```

## Usage

1. Start the bot: `/start`
2. Paste any YouTube URL
3. Bot will download and send the video

## Supported URLs

- `https://youtube.com/watch?v=...`
- `https://youtu.be/...`
- `https://youtube.com/shorts/...`
