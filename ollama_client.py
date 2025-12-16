# ollama_client.py
import requests
from typing import Optional


OLLAMA_URL = "http://localhost:11434"
MODEL = "llama3.1:8b"


# ПАМЯТЬ СЕССИЙ

SESSION_MEMORY = {}

SYSTEM_PROMPT = """
Ты — Telegram-бот-рекомендатель.

КРИТИЧЕСКИ ВАЖНЫЕ ПРАВИЛА:
1. Отвечай ТОЛЬКО на русском языке.
2. ЗАПРЕЩЕНО выдумывать книги, фильмы или сериалы.
3. Если ты НЕ УВЕРЕН, что произведение реально существует —
   НЕ УПОМИНАЙ его.
4. Используй ТОЛЬКО общеизвестные, реально существующие произведения.
5. Если подходящих вариантов нет или ты сомневаешься —
   честно скажи об этом и предложи альтернативу.
6. Никогда не придумывай названия, авторов или описания.

Формат рекомендаций:
- 3 варианта
- Название — короткое описание
- Без лишних слов
"""

CONTINUE_WORDS = [
    "еще", "ещё", "другую", "другое", "другой",
    "а еще", "а ещё", "что-нибудь другое"
]

def detect_intent(text: str) -> Optional[str]:

    t = text.lower()

    if any(w in t for w in ["книга", "почитать", "читать", "роман"]):
        return "book"
    if any(w in t for w in ["сериал", "серии", "netflix"]):
        return "series"
    if any(w in t for w in ["фильм", "кино", "посмотреть"]):
        return "movie"

    return None

def is_continue(text: str) -> bool:
    t = text.lower()
    return any(w in t for w in CONTINUE_WORDS)

def build_prompt(user_text: str, intent: Optional[str]
) -> str:
    if intent == "book":
        task = "Порекомендуй интересные книги."
    elif intent == "movie":
        task = "Порекомендуй хорошие фильмы."
    elif intent == "series":
        task = "Порекомендуй интересные сериалы."
    else:
        task = "Задай один короткий вопрос: фильм, сериал или книга?"

    return f"""
{SYSTEM_PROMPT}

Задача:
{task}

Запрос пользователя:
{user_text}

Ответ:
""".strip()

def ask_ollama(user_text: str, user_id: int, max_tokens: int = 300) -> str:
    # получаем память пользователя
    memory = SESSION_MEMORY.get(user_id, {})
    last_intent = memory.get("intent")

    # определяем интент
    intent = detect_intent(user_text)

    # если пользователь сказал "ещё" — используем прошлый интент
    if intent is None and is_continue(user_text):
        intent = last_intent

    # если интент определён — сохраняем в память
    if intent:
        SESSION_MEMORY[user_id] = {"intent": intent}

    prompt = build_prompt(user_text, intent)

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "num_predict": max_tokens,
            "temperature": 0.4,
            "top_p": 0.9
        }
    }

    try:
        r = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json=payload,
            timeout=120
        )
        r.raise_for_status()
        data = r.json()
        response = data.get("response", "").strip()

        if len(response.split()) < 4:
            return "Хочешь ещё варианты или сменим на фильм / сериал?"

        return response
    except Exception:
        return "Что-то пошло не так. Попробуй ещё раз."
