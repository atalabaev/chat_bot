from typing import Dict

# Простая память в оперативке 
USER_STATE: Dict[int, dict] = {}

def get_state(chat_id: int) -> dict:
    if chat_id not in USER_STATE:
        USER_STATE[chat_id] = {
            "stage": "start",
            "preferences": {},
            "last_recommendation": None
        }
    return USER_STATE[chat_id]

def reset_state(chat_id: int):
    USER_STATE.pop(chat_id, None)
