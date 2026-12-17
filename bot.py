import os
import json
import logging
from urllib.parse import urlparse

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

# ==============================
# TOMAL 24/7 CINEMA BOT
# ==============================

BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])
GROUP_ID = int(os.environ["GROUP_ID"])

PLAYLIST_FILE = "playlist.json"

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)

paused = False


def load_playlist():
    if not os.path.exists(PLAYLIST_FILE):
        return []

    try:
        with open(PLAYLIST_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return []


def save_playlist(items):
    with open(PLAYLIST_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


def is_admin(update: Update):
    user = update.effective_user
    return user is not None and user.id == ADMIN_ID


def in_group(update: Update):
    chat = update.effective_chat
    return chat is not None and chat.id == GROUP_ID


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "🎬 Welcome to TOMAL 24/7 CINEMA!\n\n"
        "🍿 Cinema Control Bot is online.\n"
        "Use /help to see commands."
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "🎬 TOMAL CINEMA COMMANDS\n\n"
        "/start - Start bot\n"
        "/help - Show commands\n"
        "/status - Bot status\n"
        "/playlist - Show playlist\n\n"
        "ADMIN COMMANDS:\n"
        "/add URL - Add video link\n"
        "/next - Remove next queued item\n"
        "/pause - Pause playlist\n"
        "/resume - Resume playlist\n"
        "/clear - Clear playlist"
    )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    items = load_playlist()
    state = "⏸ Paused" if paused else "▶️ Ready"

    await update.effective_message.reply_text(
        "🎬 TOMAL 24/7 CINEMA STATUS\n\n"
        "🤖 Bot: Online\n"
        f"📋 Playlist items: {len(items)}\n"
        f"📡 Playlist state: {state}\n"
        "⚠️ Live video streaming: Not connected"
    )


async def playlist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    items = load_playlist()

    if not items:
        await update.effective_message.reply_text(
            "📭 Playlist is empty.\nUse /add URL to add a link."
        )
        return

    lines = ["🎬 CINEMA PLAYLIST\n"]

    for index, item in enumerate(items[:20], start=1):
        lines.append(f"{index}. {item['title']}\n{item['url']}")

    if len(items) > 20:
        lines.append(f"\n...and {len(items) - 20} more.")

    await update.effective_message.reply_text("\n\n".join(lines))


async def add_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.effective_message.reply_text("⛔ Admin only.")
        return

    if not context.args:
        await update.effective_message.reply_text(
            "Usage:\n/add https://example.com/video"
        )
        return

    url = context.args[0].strip()
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        await update.effective_message.reply_text("❌ Invalid URL.")
        return

    title = " ".join(context.args[1:]).strip() or parsed.netloc

    items = load_playlist()
    items.append({"title": title, "url": url})
    save_playlist(items)

    await update.effective_message.reply_text(
        f"✅ Added to playlist!\n\n"
        f"🎬 {title}\n"
        f"📋 Total items: {len(items)}"
    )


async def next_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.effective_message.reply_text("⛔ Admin only.")
        return

    items = load_playlist()

    if not items:
        await update.effective_message.reply_text("📭 Playlist is empty.")
        return

    item = items.pop(0)
    save_playlist(items)

    await update.effective_message.reply_text(
        "⏭ Removed next item from queue:\n"
        f"🎬 {item['title']}\n\n"
        "⚠️ This command does not start a video stream."
    )


async def pause(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global paused

    if not is_admin(update):
        await update.effective_message.reply_text("⛔ Admin only.")
        return

    paused = True
    await update.effective_message.reply_text("⏸ Playlist paused.")


async def resume(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global paused

    if not is_admin(update):
        await update.effective_message.reply_text("⛔ Admin only.")
        return

    paused = False
    await update.effective_message.reply_text("▶️ Playlist resumed.")


async def clear_playlist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.effective_message.reply_text("⛔ Admin only.")
        return

    save_playlist([])
    await update.effective_message.reply_text("🗑 Playlist cleared.")


async def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("playlist", playlist))
    app.add_handler(CommandHandler("add", add_video))
    app.add_handler(CommandHandler("next", next_video))
    app.add_handler(CommandHandler("pause", pause))
    app.add_handler(CommandHandler("resume", resume))
    app.add_handler(CommandHandler("clear", clear_playlist))

    logger.info("TOMAL CINEMA BOT starting...")

    await app.initialize()
    await app.start()
    await app.updater.start_polling()

    try:
        import asyncio
        await asyncio.Event().wait()
    finally:
        await app.updater.stop()
        await app.stop()
        await app.shutdown()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
