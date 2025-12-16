"""
bot.py — Telegram-бот с локальным ИИ (Ollama)
"""
import time
import logging
import os
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters
from dotenv import load_dotenv
from ollama_client import ask_ollama

# ===== ENV =====
load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
if not TELEGRAM_TOKEN:
    raise RuntimeError("TELEGRAM_TOKEN не задан")

# ===== LOGGING =====
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger("bot")

# ===== HANDLERS =====
def start(update, context):
    update.message.reply_text(
        "Привет \n"
        "Я Telegram-бот с локальным ИИ.\n"
        "Просто напиши сообщение."
    )

def on_message(update, context):
    start_time = time.time()
    text = update.message.text.strip()
    chat_id = update.effective_user.id

    logger.info("Message from %s: %s", chat_id, text)

    user_id = update.effective_user.id
    reply = ask_ollama(text, user_id)
 

    if len(reply) > 3800:
        reply = reply[:3800] + "\n\n(ответ сокращён)"

    update.message.reply_text(reply)

    logger.info(
        "Reply sent to %s in %d ms",
        chat_id,
        int((time.time() - start_time) * 1000)
    )

def error_handler(update, context):
    logger.exception("Telegram error: %s", context.error)

# ===== MAIN =====
def main():
    updater = Updater(TELEGRAM_TOKEN, use_context=True)
    dp = updater.dispatcher

    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(MessageHandler(Filters.text & ~Filters.command, on_message))
    dp.add_error_handler(error_handler)

    logger.info("Bot started")
    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()
