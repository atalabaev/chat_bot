# Telegram Recommender Bot + Generative layer

 Telegram-бот-рекомендатель (retrieval + generative layer).

## Что делает
- Retrieval: sentence-transformers -> эмбеддинги -> NearestNeighbors.
- Генерация: OpenAI Chat (по умолчанию), fallback — шаблон.
- Логи: `qa_log.jsonl` (все запросы/ответы/кандидаты/промпты) и `bot.log`.

## Установка
1. Создайте виртуальное окружение и установите зависимости:
```bash
pip install -r requirements.txt
