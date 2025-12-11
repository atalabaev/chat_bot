cat > restore_files.sh <<'SH'
#!/usr/bin/env bash
set -e

echo "Backup existing files to ./backup_dir (if any)"
mkdir -p backup_dir
for f in bot.py config.py build_index.py generate_catalog.py generator.py recommender.py utils_logging.py requirements.txt; do
  if [ -f "$f" ]; then
    mv "$f" "backup_dir/$f.$(date +%s)"
  fi
done

echo "Writing new files..."

cat > requirements.txt <<'REQ'
python-dotenv==1.0.0
python-telegram-bot==13.15
sentence-transformers==2.2.2
scikit-learn==1.2.2
numpy==1.24.3
joblib==1.2.0
tqdm==4.65.0
openai==0.28.0
REQ

cat > config.py <<'PY'
import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
MODEL_NAME = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
ITEMS_FILE = os.getenv("ITEMS_FILE", "items.json")
INDEX_FILE = os.getenv("INDEX_FILE", "index.joblib")
EMBEDDINGS_FILE = os.getenv("EMBEDDINGS_FILE", "embeddings.npy")
QA_LOGFILE = os.getenv("QA_LOGFILE", "qa_log.jsonl")

CANDIDATE_K = int(os.getenv("CANDIDATE_K", "10"))
TOP_K = int(os.getenv("TOP_K", "5"))

GEN_BACKEND = os.getenv("GEN_BACKEND", "openai")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")
OPENAI_MAX_TOKENS = int(os.getenv("OPENAI_MAX_TOKENS", "256"))

BOT_LOGFILE = os.getenv("BOT_LOGFILE", "bot.log")
PY

cat > generate_catalog.py <<'PY'
#!/usr/bin/env python3
import json
import random
import os
import argparse
from datetime import datetime

random.seed(42)

MOVIE_GENRES = [
    "sci-fi","thriller","drama","comedy","action","adventure","fantasy",
    "romance","horror","mystery","crime","noir","historical","war","animation",
    "family","musical","biopic","documentary","psychological","space","epic"
]

BOOK_GENRES = [
    "fiction","non-fiction","dystopia","fantasy","sci-fi","classic","history",
    "philosophical","mystery","thriller","romance","young-adult","self-help",
    "business","popular-science","biography","horror","adventure","poetry"
]

FIRST_NAMES = ["Алексей","Иван","Дмитрий","Сергей","Андрей","Ольга","Екатерина","Мария","Наталья","Анна",
               "Michael","James","John","David","Robert","Emily","Emma","Olivia","Liam","Noah"]
LAST_NAMES = ["Иванов","Петров","Сидоров","Кузнецов","Smirnov","Johnson","Williams","Brown","Jones","Miller",
              "Garcia","Rodriguez","Martinez","Hernandez","Lopez"]

ADJECTIVES = ["Тёмный","Светлый","Забытый","Последний","Первый","Секретный","Вечный","Скрытый","Далекий","Ближайший",
              "Звёздный","Ночной","Дневной","Красный","Синий","Таинственный","Дикий","Безмолвный"]
NOUNS = ["путь","мгновение","мир","город","одинокий","прыжок","порядок","память","судьба","предел",
         "врата","океан","машина","эксперимент","игра","страж","легенда","письмо","хроники","тропа"]

BOOK_SUBTITLES = [
    "история, изменившая всё",
    "рассказ о любви и потере",
    "руководство для начинающих",
    "очерк о будущем человечества",
    "повесть о дружбе и предательстве",
    "анализ эпохи перемен",
    "путеводитель по неизведанному"
]

MOVIE_SUBTITLES = [
    "эпическая история о выборе",
    "путешествие сквозь время",
    "битва за правду",
    "тайна, которую никто не ожидал",
    "в поисках смысла",
    "борьба за выживание"
]

def rand_name():
    return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"

def make_title(item_type: str):
    title = f"{random.choice(ADJECTIVES)} {random.choice(NOUNS)}"
    if random.random() < 0.35:
        if item_type == "book":
            title = f"{title}. {random.choice(BOOK_SUBTITLES).capitalize()}"
        else:
            title = f"{title}. {random.choice(MOVIE_SUBTITLES).capitalize()}"
    return title

def make_description(item_type: str, tags):
    base = []
    if item_type == "movie":
        base.append("Киноистория, сочетающая сильные эмоции и визуальные решения.")
    else:
        base.append("Книга, затрагивающая важные темы и показывающая глубокие персонажи.")
    base.append(f"Жанры: {', '.join(tags[:3])}.")
    if random.random() < 0.6:
        motif = random.choice([
            "Исследует человеческую природу и моральные дилеммы.",
            "Полна неожиданных поворотов и напряжённых сцен.",
            "Сильная эмоциональная линия и колоритные персонажи.",
            "Содержит философские размышления о будущем и памяти.",
            "Динамичный сюжет с акцентом на действия и приключения."
        ])
        base.append(motif)
    desc = " ".join(base)
    return desc

def make_tags(item_type: str):
    tags = set()
    pool = MOVIE_GENRES if item_type == "movie" else BOOK_GENRES
    k = random.choices([2,3,4], weights=[0.5,0.35,0.15])[0]
    while len(tags) < k:
        tags.add(random.choice(pool))
    return list(tags)

def make_item(item_type: str, idx: int):
    id_prefix = "m" if item_type == "movie" else "b"
    item_id = f"{id_prefix}{idx:04d}"
    title = make_title(item_type)
    tags = make_tags(item_type)
    desc = make_description(item_type, tags)
    year = random.randint(1950, datetime.now().year)
    creator = rand_name()
    rating = round(random.uniform(4.0, 9.8), 1) if item_type == "movie" else round(random.uniform(2.5, 9.6), 1)
    cover_url = f"https://example.com/covers/{item_id}.jpg"
    return {
        "id": item_id,
        "title": title,
        "description": desc,
        "tags": tags,
        "type": item_type,
        "year": year,
        "creator": creator,
        "rating": rating,
        "cover_url": cover_url
    }

def generate(count=200, movie_fraction=0.6, out_file="items.json", genres_dir="genres"):
    os.makedirs(genres_dir, exist_ok=True)
    items = []
    movies_n = int(count * movie_fraction)
    books_n = count - movies_n
    idx = 1
    for i in range(movies_n):
        items.append(make_item("movie", idx))
        idx += 1
    for i in range(books_n):
        items.append(make_item("book", idx))
        idx += 1
    random.shuffle(items)
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    genre_map = {}
    for it in items:
        for g in it.get("tags", []):
            genre_map.setdefault(g, []).append(it)
    for g, lst in genre_map.items():
        safe_name = g.replace(" ", "_")
        path = os.path.join(genres_dir, f"{safe_name}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(lst, f, ensure_ascii=False, indent=2)
    print(f"Saved {len(items)} items to {out_file} and {len(genre_map)} genre files to {genres_dir}/")
    return items

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate items.json catalog")
    parser.add_argument("--count", type=int, default=200, help="Total number of items to generate (default 200)")
    parser.add_argument("--out", type=str, default="items.json", help="Output items json file")
    parser.add_argument("--genres-dir", type=str, default="genres", help="Directory to store per-genre files")
    parser.add_argument("--movie-fraction", type=float, default=0.6, help="Fraction of items that are movies (default 0.6)")
    args = parser.parse_args()
    generate(count=args.count, movie_fraction=args.movie_fraction, out_file=args.out, genres_dir=args.genres_dir)
PY

cat > build_index.py <<'PY'
"""
build_index.py
Запустить один раз или после обновления items.json:
python3 build_index.py
"""
import json
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.neighbors import NearestNeighbors
import joblib
from config import ITEMS_FILE, INDEX_FILE, EMBEDDINGS_FILE, MODEL_NAME

def load_items(path):
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data

def build_embeddings(model_name, items):
    model = SentenceTransformer(model_name)
    texts = []
    for it in items:
        tags = " ".join(it.get("tags", []))
        text = f"{it.get('title','')}. {it.get('description','')} {tags}"
        texts.append(text)
    embeddings = model.encode(texts, show_progress_bar=True, convert_to_numpy=True)
    return embeddings, texts

def build_and_save(items_path=ITEMS_FILE, model_name=MODEL_NAME):
    print(f"Loading items from {items_path}...")
    items = load_items(items_path)
    if len(items) == 0:
        raise ValueError("items.json пуст или не найден")
    print(f"Building embeddings with model {model_name} ...")
    embeddings, texts = build_embeddings(model_name, items)
    n_neighbors = min(10, len(items))
    print("Fitting NearestNeighbors index...")
    nn = NearestNeighbors(n_neighbors=n_neighbors, metric='cosine', algorithm='auto')
    nn.fit(embeddings)
    print(f"Saving index to {INDEX_FILE} and embeddings to {EMBEDDINGS_FILE} ...")
    joblib.dump({
        "nn": nn,
        "items": items,
        "texts": texts,
        "model_name": model_name
    }, INDEX_FILE)
    np.save(EMBEDDINGS_FILE, embeddings)
    print("Index build complete.")

if __name__ == "__main__":
    build_and_save()
PY

cat > recommender.py <<'PY'
"""
recommender.py
Возвращает candidates (top CANDIDATE_K) с полями id,title,description,tags,type,score,year,creator,rating
"""
import joblib
from sentence_transformers import SentenceTransformer
from config import INDEX_FILE, MODEL_NAME, CANDIDATE_K
import logging

logger = logging.getLogger(__name__)

class Recommender:
    def __init__(self, index_file=INDEX_FILE, model_name=MODEL_NAME):
        self.index_file = index_file
        self._load_index()
        self.model = SentenceTransformer(model_name)

    def _load_index(self):
        data = joblib.load(self.index_file)
        self.nn = data["nn"]
        self.items = data["items"]
        self.texts = data["texts"]
        self.model_name = data.get("model_name", MODEL_NAME)
        logger.info(f"Loaded index from {self.index_file}, items={len(self.items)}")

    def recommend_candidates(self, query: str, top_k=CANDIDATE_K, filter_type: str = None, filter_tags=None):
        q_emb = self.model.encode([query], convert_to_numpy=True)
        n_neighbors = min(len(self.items), max(top_k, CANDIDATE_K))
        distances, indices = self.nn.kneighbors(q_emb, n_neighbors=n_neighbors)
        distances = distances[0]
        indices = indices[0]
        sims = 1 - distances
        candidates = []
        for idx, sim in zip(indices, sims):
            item = self.items[idx]
            c = {
                "id": item["id"],
                "title": item.get("title"),
                "description": item.get("description"),
                "tags": item.get("tags", []),
                "type": item.get("type", None),
                "year": item.get("year"),
                "creator": item.get("creator"),
                "rating": item.get("rating"),
                "score": float(sim)
            }
            candidates.append(c)
        if filter_type:
            candidates = [c for c in candidates if c.get("type") == filter_type]
        if filter_tags:
            tags_set = set([t.lower() for t in filter_tags])
            candidates = [c for c in candidates if tags_set & set([t.lower() for t in c.get("tags", [])])]
        candidates = sorted(candidates, key=lambda x: x["score"], reverse=True)
        return candidates[:top_k]

if __name__ == "__main__":
    r = Recommender()
    res = r.recommend_candidates("посоветуй фильм про космос", top_k=3)
    for e in res:
        print(e["title"], e["score"])
PY

cat > generator.py <<'PY'
"""
generator.py
Генерация человека-понятного ответа на основе user_query + candidates.
Поддерживает backend=openai или template (fallback).
"""
import time
from typing import List, Dict, Any, Optional
from config import GEN_BACKEND, OPENAI_API_KEY, OPENAI_MODEL, OPENAI_MAX_TOKENS
import logging
from utils_logging import logger

log = logging.getLogger(__name__)

_openai_available = False
if GEN_BACKEND == "openai":
    try:
        import openai
        if OPENAI_API_KEY:
            openai.api_key = OPENAI_API_KEY
            _openai_available = True
        else:
            log.warning("OPENAI_API_KEY не задан — переключаемся на template backend")
    except Exception as e:
        log.exception("Не удалось импортировать openai, fallback к template: %s", e)

def _build_system_prompt() -> str:
    return (
        "Ты — дружелюбный помощник, дающий рекомендации по фильмам и книгам.\n"
        "Дай короткое вступление и затем пронумерованный список рекомендаций (title + краткая причина). "
        "Не придумывай фактов о содержаних; опирайся на предоставленные названия/описания."
    )

def _build_user_prompt(user_query: str, candidates: List[Dict[str, Any]]) -> str:
    cand_texts = []
    for i, c in enumerate(candidates, start=1):
        tags = ", ".join(c.get("tags", []))
        cand_texts.append(f"{i}. {c.get('title')} — {c.get('description')[:200]} (tags: {tags}) (score: {c.get('score'):.3f})")
    cand_block = "\n".join(cand_texts)
    prompt = (
        f"Пользователь: «{user_query}».\n\n"
        f"Кандидаты:\n{cand_block}\n\n"
        "Сформируй ответ: введение + до 5 рекомендаций с кратким объяснением, почему подходит каждая."
    )
    return prompt

def generate(user_query: str, candidates: List[Dict[str, Any]], top_k:int=5) -> Dict[str, Any]:
    timestamp = time.strftime("%Y-%m-%dT%H:%M:%S")
    used = candidates[:top_k]
    prompt_user = _build_user_prompt(user_query, used)
    system_prompt = _build_system_prompt()

    if GEN_BACKEND == "openai" and _openai_available:
        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt_user}
            ]
            resp = openai.ChatCompletion.create(
                model=OPENAI_MODEL,
                messages=messages,
                max_tokens=OPENAI_MAX_TOKENS,
                temperature=0.7
            )
            text = resp['choices'][0]['message']['content'].strip()
            out = {
                "text": text,
                "backend": "openai",
                "model": OPENAI_MODEL,
                "prompt": {"system": system_prompt, "user": prompt_user},
                "raw": resp,
                "timestamp": timestamp
            }
            logger.info("Generator (openai) produced text len=%d", len(text))
            return out
        except Exception as e:
            logger.exception("OpenAI failed, fallback to template: %s", e)
            return _template_generate(user_query, used, prompt_user, timestamp, error=str(e))
    else:
        return _template_generate(user_query, used, prompt_user, timestamp)

def _template_generate(user_query, used_candidates, prompt_user, timestamp, error:Optional[str]=None):
    lines = []
    lines.append(f"По запросу «{user_query}» вот рекомендации:")
    for i, c in enumerate(used_candidates, start=1):
        title = c.get("title")
        desc = c.get("description") or ""
        if len(desc) > 160:
            desc_short = desc[:160].rsplit('.',1)[0] + "..."
            if len(desc_short) < 20:
                desc_short = desc[:160] + "..."
        else:
            desc_short = desc
        why = f" (теги: {', '.join(c.get('tags', []))})" if c.get("tags") else ""
        lines.append(f"{i}. {title} — {desc_short}{why}")
    if error:
        lines.append("\n(Примечание: генерация через OpenAI завершилась с ошибкой; показаны шаблонные рекомендации.)")
    text = "\n\n".join(lines)
    out = {
        "text": text,
        "backend": "template",
        "model": "template",
        "prompt": {"user": prompt_user},
        "raw": None,
        "timestamp": timestamp,
        "error": error
    }
    logger.info("Generator (template) produced text len=%d", len(text))
    return out
PY

cat > utils_logging.py <<'PY'
import logging
import json
import time
from uuid import uuid4
from config import QA_LOGFILE, BOT_LOGFILE

def setup_logger(name=__name__, log_file=BOT_LOGFILE, level=logging.INFO):
    logger = logging.getLogger(name)
    if not logger.handlers:
        fh = logging.FileHandler(log_file, encoding='utf-8')
        fmt = logging.Formatter('%(asctime)s %(levelname)s %(name)s: %(message)s')
        fh.setFormatter(fmt)
        logger.setLevel(level)
        logger.addHandler(fh)
    return logger

logger = setup_logger('recommender_bot')

def log_qa(user_text, bot_text, session_id=None, intent=None, intent_score=None, extra=None):
    if session_id is None:
        session_id = str(uuid4())
    rec = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "session_id": session_id,
        "user_text": user_text,
        "bot_text": bot_text,
        "intent": intent,
        "intent_score": intent_score
    }
    if extra:
        rec.update(extra)
    with open(QA_LOGFILE, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    logger.info(f"Logged QA session={session_id} user={user_text[:60]!r} bot={bot_text[:60]!r}")
PY

cat > bot.py <<'PY'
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
PY

chmod +x restore_files.sh
echo "Done. Run './restore_files.sh' to restore files (this will backup existing ones in ./backup_dir)."
