from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from config import PERSONAS


def persona_keyboard(current: str) -> InlineKeyboardMarkup:
    """Клавиатура выбора личности."""
    buttons = []
    for key, p in PERSONAS.items():
        label = f"{'✅ ' if key == current else ''}{p['emoji']} {p['name']}"
        buttons.append(InlineKeyboardButton(text=label, callback_data=f"persona:{key}"))

    # По 2 кнопки в ряд
    rows = [buttons[i:i+2] for i in range(0, len(buttons), 2)]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🎭 Сменить личность", callback_data="menu:persona"),
            InlineKeyboardButton(text="🗑 Очистить историю", callback_data="menu:clear"),
        ],
        [
            InlineKeyboardButton(text="📊 Статистика", callback_data="menu:stats"),
            InlineKeyboardButton(text="ℹ️ Помощь", callback_data="menu:help"),
        ],
    ])
