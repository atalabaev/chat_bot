"""
bot.py — запуск Telegram-бота (polling).
"""
import logging
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters
from recommender import Recommender
from generator import generate
from utils_logging import logger, log_qa
from config import TELEGRAM_TOKEN, TOP_K
import os
import time

if TELEGRAM_TOKEN is None:
    raise RuntimeError("TELEGRAM_TOKEN не задан. Установите в .env или в окружении")

rec = Recommender()

def start(update, context):
    update.message.reply_text(
        "Привет! Я бот-рекомендатель. Напиши, например: «посоветуй фильм про космос»."
    )

def help_cmd(update, context):
    update.message.reply_text(
        "Примеры:\n- посоветуй фильм про космос\n- хочу книгу про антиутопии\nМожно указать 'movie' или 'book' в тексте."
    )

def on_message(update, context):
    start_time = time.time()
    try:
        user_text = update.message.text.strip()
    except Exception:
        user_text = "<non-text message>"
    chat_id = getattr(update.effective_user, "id", "unknown")
    session_id = f"tg-{chat_id}"
    logger.info("Received message from %s: %s", chat_id, user_text[:200])

    filter_type = None
    t = user_text.lower() if isinstance(user_text, str) else ""
    if "movie" in t or "фильм" in t:
        filter_type = "movie"
    if "book" in t or "книга" in t:
        filter_type = "book"

    try:
        logger.info("Calling recommender.recommend_candidates(query=%r, filter_type=%r)", user_text[:120], filter_type)
        candidates = rec.recommend_candidates(user_text, top_k=TOP_K, filter_type=filter_type)
        logger.info("Recommender returned %d candidates", len(candidates))
    except Exception as e:
        logger.exception("Error during retrieval: %s", e)
        try:
            update.message.reply_text("Ошибка при поиске рекомендаций. Попробуйте позже.")
        except Exception as e2:
            logger.exception("Failed to send error message to user: %s", e2)
        log_qa(user_text=user_text, bot_text=f"ERROR_RETRIEVAL: {e}", session_id=session_id)
        return

    try:
        logger.info("Calling generator.generate with %d candidates", min(len(candidates), TOP_K))
        gen_out = generate(user_text, candidates, top_k=TOP_K)
        reply_text = gen_out.get("text") or ""
        logger.info("Generator backend=%s model=%s produced length=%d", gen_out.get("backend"), gen_out.get("model"), len(reply_text))
    except Exception as e:
        logger.exception("Error during generation: %s", e)
        if candidates:
            lines = [f"Рекомендации по запросу «{user_text}»:"]
            for i, c in enumerate(candidates[:TOP_K], start=1):
                lines.append(f"{i}. {c.get('title')} — {c.get('description')}")
            reply_text = "\n\n".join(lines)
        else:
            reply_text = "Извините, ничего не нашёл."

    if len(reply_text) > 3800:
        logger.info("Reply length %d > 3800, truncating", len(reply_text))
        reply_text = reply_text[:3800] + "\n\n(Сокращено...)"

    try:
        update.message.reply_text(reply_text)
        logger.info("Reply sent to %s (len=%d)", chat_id, len(reply_text))
    except Exception as e:
        logger.exception("Failed to send reply to user: %s", e)
        try:
            update.message.reply_text("Извините, произошла ошибка при отправке ответа.")
        except Exception:
            logger.exception("Also failed to send fallback error message.")

    latency_ms = int((time.time() - start_time) * 1000)
    rec_ids = [c["id"] for c in candidates] if candidates else []
    extra = {
        "rec_ids": rec_ids,
        "generator_backend": gen_out.get("backend") if 'gen_out' in locals() else None,
        "generator_model": gen_out.get("model") if 'gen_out' in locals() else None,
        "latency_ms": latency_ms
    }
    log_qa(user_text=user_text, bot_text=reply_text, session_id=session_id, extra=extra)

def error_handler(update, context):
    logger.exception("Update caused error: %s", context.error)

def main():
    updater = Updater(TELEGRAM_TOKEN, use_context=True)
    dp = updater.dispatcher

    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("help", help_cmd))
    dp.add_handler(MessageHandler(Filters.text & ~Filters.command, on_message))
    dp.add_error_handler(error_handler)

    logger.info("Starting bot (polling)...")
    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()
