#!/usr/bin/env python3
"""
YouTube Downloader Telegram Bot
A simple bot that downloads YouTube videos and sends them to users.

Usage:
    1. Send /start to get welcome message
    2. Send any YouTube URL to download the video
    3. Bot will download and send the video file

Environment Variables:
    BOT_TOKEN - Your Telegram Bot Token from @BotFather
"""

import os
import logging
import asyncio
import tempfile
from pathlib import Path

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
    ConversationHandler,
)
import yt_dlp

# ── Logging ──────────────────────────────────────────────
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ── Config ───────────────────────────────────────────────
BOT_TOKEN = os.environ.get("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN environment variable is required!")

# Temp directory for downloads
DOWNLOAD_DIR = Path(tempfile.gettempdir()) / "yt_downloads"
DOWNLOAD_DIR.mkdir(exist_ok=True)

# ── YouTube Download Logic ───────────────────────────────

def download_youtube_video(url: str, output_dir: Path) -> str:
    """
    Download YouTube video using yt-dlp.
    Returns the path to downloaded file.
    """
    # Unique filename based on video ID
    outtmpl = str(output_dir / "%(id)s.%(ext)s")
    
    ydl_opts = {
        "format": "best[filesize<50M]/best[filesize<100M]/best",
        "outtmpl": outtmpl,
        "merge_output_format": "mp4",
        "quiet": True,
        "no_warnings": True,
        "cookiefile": None,  # No cookies needed for public videos
        "headers": {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        },
    }
    
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        
        # Handle case where extension might differ
        if os.path.exists(filename):
            return filename
        
        # Try to find the actual file
        video_id = info.get("id", "")
        for ext in ["mp4", "webm", "mkv"]:
            candidate = output_dir / f"{video_id}.{ext}"
            if candidate.exists():
                return str(candidate)
        
        return filename


# ── Bot Handlers ─────────────────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send welcome message when /start is issued."""
    welcome_text = (
        "🎬 *YouTube Video Downloader Bot*\n\n"
        "Welcome! Send me any YouTube link and I'll download the video for you.\n\n"
        "*How to use:*\n"
        "1. Copy any YouTube video URL\n"
        "2. Paste it here\n"
        "3. I'll download and send the video!\n\n"
        "⚡ Fast & Reliable!"
    )
    await update.message.reply_text(welcome_text, parse_mode="Markdown")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send help message."""
    help_text = (
        "📖 *Help*\n\n"
        "Just send a YouTube video URL to download it.\n\n"
        "*Supported URLs:*\n"
        "• https://youtube.com/watch?v=...\n"
        "• https://youtu.be/...\n"
        "• https://youtube.com/shorts/...\n\n"
        "*Commands:*\n"
        "/start - Start the bot\n"
        "/help - Show this help message\n\n"
        "If download fails, try again or check if the video is public."
    )
    await update.message.reply_text(help_text, parse_mode="Markdown")


async def download_video(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle YouTube URL messages and download video."""
    url = update.message.text.strip()
    chat_id = update.effective_chat.id
    
    # Check if it's a valid YouTube URL
    if not any(domain in url for domain in ["youtube.com", "youtu.be", "youtube.be"]):
        await update.message.reply_text(
            "⚠️ Please send a valid YouTube URL.\n"
            "Example: https://youtube.com/watch?v=xxxxx"
        )
        return
    
    # Send processing message
    processing_msg = await update.message.reply_text("⏳ Downloading video, please wait...")
    
    try:
        # Download video
        loop = asyncio.get_event_loop()
        file_path = await loop.run_in_executor(
            None, download_youtube_video, url, DOWNLOAD_DIR
        )
        
        if not os.path.exists(file_path):
            await processing_msg.edit_text("❌ Failed to download video. Please try again.")
            return
        
        file_size = os.path.getsize(file_path)
        
        # Check file size (Telegram limit: 2GB for bots, but let's warn for large files)
        if file_size > 1.9 * 1024 * 1024 * 1024:  # 1.9 GB
            await processing_msg.edit_text(
                "❌ Video is too large to send via Telegram (max 2GB).\n"
                "Try a shorter video."
            )
            os.remove(file_path)
            return
        
        # Update message
        size_mb = file_size / (1024 * 1024)
        await processing_msg.edit_text(f"📤 Uploading video ({size_mb:.1f} MB)...")
        
        # Send video to user
        with open(file_path, "rb") as video_file:
            await context.bot.send_video(
                chat_id=chat_id,
                video=video_file,
                caption="✅ Here is your video!",
                supports_streaming=True,
            )
        
        # Clean up
        await processing_msg.delete()
        os.remove(file_path)
        
    except Exception as e:
        logger.error(f"Error downloading video: {e}")
        await processing_msg.edit_text(
            f"❌ Error: {str(e)}\n\n"
            "Please try again or check if the video is accessible."
        )


async def unknown(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle unknown commands."""
    await update.message.reply_text(
        "I don't understand that command. Send /help for usage info."
    )


# ── Main ─────────────────────────────────────────────────

def main() -> None:
    """Start the bot."""
    logger.info("Starting YouTube Downloader Bot...")
    
    # Build application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, download_video)
    )
    application.add_handler(MessageHandler(filters.COMMAND, unknown))
    
    # Run the bot
    application.run_polling()


if __name__ == "__main__":
    main()
