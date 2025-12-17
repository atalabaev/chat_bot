import requests
import json

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3.1:8b"

SYSTEM_PROMPT = """
Ты — дружелюбный Telegram-бот, который помогает выбрать фильм, сериал или книгу.
Говори ТОЛЬКО на русском языке.
Не смешивай языки.
Не выдумывай несуществующие фильмы и книги.
Если не уверен — честно скажи об этом.
Отвечай кратко, тепло и по делу.
"""

def ask_ollama(prompt: str) -> str:
    payload = {
        "model": MODEL,
        "prompt": f"{SYSTEM_PROMPT}\n\nПользователь: {prompt}\nБот:",
        "stream": False
    }

    r = requests.post(OLLAMA_URL, json=payload, timeout=120)
    r.raise_for_status()
    return r.json()["response"].strip()
