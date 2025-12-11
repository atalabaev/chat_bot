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
