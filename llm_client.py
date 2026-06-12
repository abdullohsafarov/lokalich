import aiohttp
import logging
from config import LM_STUDIO_URL, LM_MODEL, MAX_TOKENS, TEMPERATURE

logger = logging.getLogger(__name__)


async def ask_llm(messages: list[dict]) -> str:
    """Отправляет историю сообщений в LM Studio и возвращает ответ."""
    payload = {
        "model": LM_MODEL,
        "messages": messages,
        "max_tokens": MAX_TOKENS,
        "temperature": TEMPERATURE,
        "stream": False,
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                LM_STUDIO_URL,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=120),
            ) as resp:
                if resp.status != 200:
                    text = await resp.text()
                    logger.error(f"LM Studio error {resp.status}: {text}")
                    return f"❌ Ошибка сервера LM Studio (код {resp.status}). Проверь, что модель загружена."

                data = await resp.json()
                return data["choices"][0]["message"]["content"].strip()

    except aiohttp.ClientConnectorError:
        return "❌ Не могу подключиться к LM Studio. Убедись, что сервер запущен на порту 1234."
    except asyncio.TimeoutError:
        return "⏳ Модель думает слишком долго. Попробуй позже или упрости запрос."
    except Exception as e:
        logger.exception(e)
        return f"❌ Неожиданная ошибка: {e}"


# нужен импорт asyncio в модуле
import asyncio  # noqa: E402 (moved here to avoid circular at top)
