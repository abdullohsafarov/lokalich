from collections import defaultdict
from config import MAX_HISTORY_MESSAGES, PERSONAS

# Хранилище: { user_id: { "persona": str, "history": [...] } }
_store: dict[int, dict] = defaultdict(lambda: {
    "persona": "default",
    "history": [],
})


def get_state(user_id: int) -> dict:
    return _store[user_id]


def get_persona_key(user_id: int) -> str:
    return _store[user_id]["persona"]


def set_persona(user_id: int, key: str) -> None:
    _store[user_id]["persona"] = key
    # Сбрасываем историю при смене личности
    _store[user_id]["history"] = []


def add_message(user_id: int, role: str, content: str) -> None:
    history = _store[user_id]["history"]
    history.append({"role": role, "content": content})
    # Обрезаем до лимита (сохраняем последние N пар)
    if len(history) > MAX_HISTORY_MESSAGES:
        _store[user_id]["history"] = history[-MAX_HISTORY_MESSAGES:]


def get_messages_for_llm(user_id: int) -> list[dict]:
    """Собирает финальный список: system prompt + история."""
    persona_key = get_persona_key(user_id)
    persona = PERSONAS.get(persona_key, PERSONAS["default"])
    system = {"role": "system", "content": persona["prompt"]}
    return [system] + list(_store[user_id]["history"])


def clear_history(user_id: int) -> None:
    _store[user_id]["history"] = []


def get_history_len(user_id: int) -> int:
    return len(_store[user_id]["history"])
