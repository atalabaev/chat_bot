import logging
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters
from collections import defaultdict
from config import TELEGRAM_TOKEN
from ollama_client import ask_ollama

# ---------------- LOGGING ----------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("bot.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("evening_bot")

# ---------------- STATE ----------------

# Храним состояние диалога в памяти (для учебного проекта достаточно)
user_state = defaultdict(lambda: {
    "stage": "start",          # start → collect_preferences → choose_type → recommend → followup
    "preferences": "",         # сырой текст предпочтений
    "content_type": None       # фильм / сериал / книга
})

# ---------------- HANDLERS ----------------

def start(update, context):
    chat_id = update.effective_chat.id
    user_state[chat_id] = {
        "stage": "start",
        "preferences": "",
        "content_type": None
    }

    update.message.reply_text(
        "Привет! 😊\n"
        "Я помогу выбрать фильм, сериал или книгу для приятного вечера.\n\n"
        "Можешь написать, например:\n"
        "— Хочу фильм\n"
        "— Я хочу загрузить свои предпочтения\n"
        "— Посоветуй что-нибудь для людей за 35"
    )

# ---------------- MAIN LOGIC ----------------

def on_message(update, context):
    chat_id = update.effective_chat.id
    text = update.message.text.strip().lower()
    state = user_state[chat_id]

    logger.info("Message from %s | stage=%s | text=%s", chat_id, state["stage"], text)

    # --- ПОЛЬЗОВАТЕЛЬ ХОЧЕТ ЗАГРУЗИТЬ ПРЕДПОЧТЕНИЯ ---
    if "загруз" in text and "предпочт" in text:
        state["stage"] = "collect_preferences"
        update.message.reply_text(
            "Отлично 👍\n"
            "Опиши свои предпочтения одним сообщением.\n\n"
            "Например:\n"
            "«Мне 35, люблю спокойные драмы и триллеры, не люблю ужасы»"
        )
        return

    # --- СБОР ПРЕДПОЧТЕНИЙ ---
    if state["stage"] == "collect_preferences":
        state["preferences"] = text
        state["stage"] = "choose_type"
        update.message.reply_text(
            "Принял 🙌\n"
            "Что будем подбирать: фильм, сериал или книгу?"
        )
        return

    # --- ОПРЕДЕЛЕНИЕ ТИПА КОНТЕНТА ---
    if "фильм" in text or "кино" in text:
        state["content_type"] = "фильм"
    elif "сериал" in text:
        state["content_type"] = "сериал"
    elif "книга" in text:
        state["content_type"] = "книга"

    if state["content_type"] and state["stage"] in ("start", "choose_type"):
        state["stage"] = "recommend"
        prompt = build_prompt(state)
        reply = ask_ollama(prompt)

        update.message.reply_text(reply)
        update.message.reply_text(
            "Если хочешь — могу предложить другие варианты или изменить условия 🙂"
        )
        state["stage"] = "followup"
        return

    # --- ПОСЛЕ РЕКОМЕНДАЦИИ ---
    if state["stage"] == "followup":
        if any(word in text for word in ["ещё", "другие", "варианты"]):
            prompt = build_prompt(state, retry=True)
            reply = ask_ollama(prompt)
            update.message.reply_text(reply)
            return

        if any(word in text for word in ["нет", "не надо", "хватит"]):
            update.message.reply_text(
                "Хорошо 😊 Если понадобится — просто напиши."
            )
            state["stage"] = "start"
            return

    # --- FALLBACK ---
    update.message.reply_text(
        "Я понял 👍\n"
        "Ты можешь:\n"
        "— загрузить предпочтения\n"
        "— написать «хочу фильм / сериал / книгу»"
    )

# ---------------- PROMPT BUILDER ----------------

def build_prompt(state: dict, retry: bool = False) -> str:
    content_type = state["content_type"] or "фильм"
    preferences = state["preferences"]

    prompt = f"""
Порекомендуй {content_type} для приятного вечера.

"""

    if preferences:
        prompt += f"Предпочтения пользователя: {preferences}\n"

    prompt += """
Дай ровно 3 варианта.
Формат:
Название — короткое описание (1 предложение).
"""

    if retry:
        prompt += "\nПредложи ДРУГИЕ варианты, не повторяясь."

    return prompt.strip()

# ---------------- MAIN ----------------

def main():
    if not TELEGRAM_TOKEN:
        raise RuntimeError("TELEGRAM_TOKEN не задан")

    updater = Updater(TELEGRAM_TOKEN, use_context=True)
    dp = updater.dispatcher

    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(MessageHandler(Filters.text & ~Filters.command, on_message))

    logger.info("Bot started")
    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()
