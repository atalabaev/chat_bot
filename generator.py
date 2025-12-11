import time, logging, os, traceback
from typing import List, Dict, Any, Optional
from pathlib import Path
from config import GEN_BACKEND, OPENAI_API_KEY, OPENAI_MODEL, OPENAI_MAX_TOKENS, BOT_LOGFILE

GPT4ALL_MODEL_PATH = os.getenv("GPT4ALL_MODEL_PATH", "models/qwen-0.5b.gguf")
GPT4ALL_MAX_TOKENS = int(os.getenv("GPT4ALL_MAX_TOKENS", "200"))

logger = logging.getLogger("generator")
if not logger.handlers:
    fh = logging.FileHandler(BOT_LOGFILE, encoding='utf-8')
    fh.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(name)s: %(message)s'))
    logger.addHandler(fh)
logger.setLevel(logging.INFO)

_gpt4all_model = None

def _build_system_prompt() -> str:
    return "Ты — дружелюбный помощник, дающий рекомендации по фильмам и книгам."

def _build_user_prompt(user_query: str, candidates: List[Dict[str, Any]]) -> str:
    cand_texts = []
    for i, c in enumerate(candidates, start=1):
        tags = ", ".join(c.get("tags", []))
        cand_texts.append(f"{i}. {c.get('title')} — {c.get('description','')[:200]} (теги: {tags}) (score: {c.get('score',0):.3f})")
    return f"Пользователь: «{user_query}».\n\nКандидаты:\n" + "\n".join(cand_texts) + "\n\nСформируй ответ: краткое введение и до 5 рекомендаций."

def _template_generate(user_query, used_candidates, prompt_user, timestamp, error:Optional[str]=None):
    lines = [f"По запросу «{user_query}» вот рекомендации:", ""]
    for i, c in enumerate(used_candidates, start=1):
        title = c.get("title","(без названия)")
        desc = c.get("description","")
        if len(desc) > 160:
            desc = desc[:150].rsplit('.',1)[0] + "..."
        tags = ", ".join(c.get("tags",[]))
        lines.append(f"{i}. {title} — {desc} (теги: {tags})")
        lines.append("")
    if error:
        lines.append(f"(Примечание: внешняя генерация недоступна: {error})")
    text = "\n".join(lines)
    logger.info("Generator (template) produced len=%d", len(text))
    return {"text": text, "backend": "template", "model": "template", "prompt": {"user": prompt_user}, "raw": None, "timestamp": timestamp, "error": error}

def _load_gpt4all_model():
    global _gpt4all_model
    if _gpt4all_model is not None:
        return _gpt4all_model, None
    try:
        from gpt4all import GPT4All
    except Exception as e:
        logger.exception("gpt4all import failed: %s", e)
        return None, "gpt4all not installed"

    p = Path(GPT4ALL_MODEL_PATH)
    if not p.exists():
        return None, f"Model not found: {p}"

    # Try the constructor that worked for you first
    try:
        m = GPT4All(model_name=p.stem, model_path=str(p.parent), allow_download=False)
        _gpt4all_model = m
        logger.info("Loaded GPT4All via model_name=%s model_path=%s", p.stem, str(p.parent))
        return _gpt4all_model, None
    except Exception as e1:
        logger.debug("GPT4All(model_name..) failed: %s", e1)

    # Fallback: try passing path string
    try:
        m = GPT4All(str(p))
        _gpt4all_model = m
        logger.info("Loaded GPT4All via GPT4All(str(path))")
        return _gpt4all_model, None
    except Exception as e2:
        logger.debug("GPT4All(str(path)) failed: %s", e2)

    return None, "All GPT4All load attempts failed"

def _gpt4all_generate(prompt: str):
    model, err = _load_gpt4all_model()
    if not model:
        return {"error": err, "text": None, "raw": None}
    try:
        out = model.generate(prompt, max_tokens=GPT4ALL_MAX_TOKENS)
        # unify to dict
        if isinstance(out, str):
            return {"error": None, "text": out.strip(), "raw": out}
        if isinstance(out, dict):
            txt = out.get("text") or out.get("response") or ""
            return {"error": None, "text": (txt or "").strip(), "raw": out}
        return {"error": None, "text": str(out).strip(), "raw": out}
    except Exception as e:
        logger.exception("gpt4all generation failed: %s", e)
        return {"error": str(e), "text": None, "raw": None}

def generate(user_query: str, candidates: List[Dict[str, Any]], top_k:int=5) -> Dict[str, Any]:
    timestamp = time.strftime("%Y-%m-%dT%H:%M:%S")
    used = candidates[:top_k]
    prompt_user = _build_user_prompt(user_query, used)
    system_prompt = _build_system_prompt()
    full_prompt = system_prompt + "\n\n" + prompt_user

    if GEN_BACKEND == "gpt4all":
        out = _gpt4all_generate(full_prompt)
        logger.info("Generator backend=gpt4all model=%s raw_repr=%s", GPT4ALL_MODEL_PATH, repr(out)[:1000])
        text = out.get("text") if isinstance(out, dict) else (out or "")
        if not text or not str(text).strip():
            logger.error("gpt4all produced empty text; falling back to template; raw=%s", repr(out)[:2000])
            return _template_generate(user_query, used, prompt_user, timestamp, error="gpt4all produced empty output")
        logger.info("Generator (gpt4all) produced text len=%d", len(text))
        return {"text": text, "backend":"gpt4all", "model": GPT4ALL_MODEL_PATH, "prompt":{"system":system_prompt,"user":prompt_user}, "raw": out.get("raw") if isinstance(out, dict) else None, "timestamp": timestamp, "error": None}

    return _template_generate(user_query, used, prompt_user, timestamp, error="no backend")

# --- overriden _gpt4all_generate with retries (appended) ---
def _gpt4all_generate(prompt: str):
    import time, random, os
    model, err = _load_gpt4all_model()
    if not model:
        return {"error": err, "text": None, "raw": None}
    tries = int(os.getenv("GPT4ALL_RETRIES","3"))
    backoff = float(os.getenv("GPT4ALL_BACKOFF","0.8"))
    variants = [
        prompt,
        "Отвечай коротко и по-русски. " + prompt,
        prompt + "\n\nОтветь коротко, 2-4 предложения."
    ]
    last_raw = None
    for i in range(tries):
        try:
            v = variants[i % len(variants)]
            out = model.generate(v, max_tokens=int(os.getenv("GPT4ALL_MAX_TOKENS","200")))
            last_raw = out
            # normalize to text
            if isinstance(out, str):
                txt = out.strip()
            elif isinstance(out, dict):
                txt = (out.get("text") or out.get("response") or "").strip()
            else:
                txt = str(out).strip()
            if txt:
                return {"error": None, "text": txt, "raw": out}
            # empty -> wait and retry
            time.sleep(backoff * (1 + 0.5*random.random()))
        except Exception as e:
            last_raw = {"exception": repr(e)}
            time.sleep(backoff * (1 + 0.5*random.random()))
    # all attempts failed or returned empty
    return {"error": "empty_after_retries", "text": None, "raw": last_raw}
# --- end patch ---
