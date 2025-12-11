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
