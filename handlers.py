import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command
from aiogram.utils.markdown import hbold, hcode

from config import PERSONAS, ALLOWED_USERS
from storage import (
    get_persona_key, set_persona, add_message,
    get_messages_for_llm, clear_history, get_history_len,
)
from llm_client import ask_llm
from keyboards import persona_keyboard, main_menu_keyboard

logger = logging.getLogger(__name__)
router = Router()


# ── Middleware: проверка доступа ────────────────────────────────────────────

def is_allowed(user_id: int) -> bool:
    if not ALLOWED_USERS:
        return True
    return user_id in ALLOWED_USERS


# ── /start ──────────────────────────────────────────────────────────────────

@router.message(CommandStart())
async def cmd_start(msg: Message):
    if not is_allowed(msg.from_user.id):
        return await msg.answer("🚫 Доступ запрещён.")

    persona_key = get_persona_key(msg.from_user.id)
    persona = PERSONAS[persona_key]
    await msg.answer(
        f"👋 Привет, {hbold(msg.from_user.first_name)}!\n\n"
        f"Я твой локальный ИИ-ассистент на базе Llama 3.1 8B.\n"
        f"Текущая личность: {persona['emoji']} {hbold(persona['name'])}\n\n"
        "Просто напиши мне что-нибудь или выбери действие:",
        reply_markup=main_menu_keyboard(),
        parse_mode="HTML",
    )


# ── /help ───────────────────────────────────────────────────────────────────

@router.message(Command("help"))
async def cmd_help(msg: Message):
    text = (
        "📖 <b>Команды бота:</b>\n\n"
        "/start — главное меню\n"
        "/persona — сменить личность ИИ\n"
        "/clear — очистить историю диалога\n"
        "/stats — статистика сессии\n"
        "/help — эта справка\n\n"
        "<b>Личности:</b>\n"
    )
    for key, p in PERSONAS.items():
        text += f"  {p['emoji']} <b>{p['name']}</b> — {p['prompt'][:60]}…\n"

    await msg.answer(text, parse_mode="HTML")


# ── /persona ─────────────────────────────────────────────────────────────────

@router.message(Command("persona"))
async def cmd_persona(msg: Message):
    if not is_allowed(msg.from_user.id):
        return
    current = get_persona_key(msg.from_user.id)
    await msg.answer(
        "🎭 Выбери личность ИИ:\n<i>При смене личности история сбрасывается.</i>",
        reply_markup=persona_keyboard(current),
        parse_mode="HTML",
    )


# ── /clear ───────────────────────────────────────────────────────────────────

@router.message(Command("clear"))
async def cmd_clear(msg: Message):
    clear_history(msg.from_user.id)
    await msg.answer("🗑 История диалога очищена. Начнём с чистого листа!")


# ── /stats ───────────────────────────────────────────────────────────────────

@router.message(Command("stats"))
async def cmd_stats(msg: Message):
    uid = msg.from_user.id
    persona_key = get_persona_key(uid)
    persona = PERSONAS[persona_key]
    hist_len = get_history_len(uid)
    await msg.answer(
        f"📊 <b>Статистика сессии</b>\n\n"
        f"👤 Пользователь: {hbold(msg.from_user.first_name)}\n"
        f"🎭 Личность: {persona['emoji']} {persona['name']}\n"
        f"💬 Сообщений в истории: {hist_len}\n",
        parse_mode="HTML",
    )


# ── Callback: inline-кнопки ───────────────────────────────────────────────

@router.callback_query(F.data.startswith("persona:"))
async def cb_select_persona(call: CallbackQuery):
    key = call.data.split(":")[1]
    if key not in PERSONAS:
        return await call.answer("Неизвестная личность", show_alert=True)

    set_persona(call.from_user.id, key)
    persona = PERSONAS[key]
    await call.message.edit_text(
        f"✅ Личность изменена на {persona['emoji']} <b>{persona['name']}</b>\n"
        f"<i>История очищена. Можно начинать новый диалог!</i>",
        parse_mode="HTML",
    )
    await call.answer()


@router.callback_query(F.data == "menu:persona")
async def cb_menu_persona(call: CallbackQuery):
    current = get_persona_key(call.from_user.id)
    await call.message.answer(
        "🎭 Выбери личность:",
        reply_markup=persona_keyboard(current),
    )
    await call.answer()


@router.callback_query(F.data == "menu:clear")
async def cb_menu_clear(call: CallbackQuery):
    clear_history(call.from_user.id)
    await call.answer("🗑 История очищена!", show_alert=True)


@router.callback_query(F.data == "menu:stats")
async def cb_menu_stats(call: CallbackQuery):
    uid = call.from_user.id
    persona_key = get_persona_key(uid)
    persona = PERSONAS[persona_key]
    hist_len = get_history_len(uid)
    await call.answer(
        f"{persona['emoji']} {persona['name']} | 💬 {hist_len} сообщ.",
        show_alert=True,
    )


@router.callback_query(F.data == "menu:help")
async def cb_menu_help(call: CallbackQuery):
    await call.message.answer(
        "Команды: /start /persona /clear /stats /help\n"
        "Или просто пиши — я отвечу! 🤖"
    )
    await call.answer()


# ── Основной обработчик текста ────────────────────────────────────────────

@router.message(F.text)
async def handle_message(msg: Message):
    uid = msg.from_user.id
    if not is_allowed(uid):
        return await msg.answer("🚫 Доступ запрещён.")

    user_text = msg.text.strip()
    if not user_text:
        return

    # Показываем "печатает..."
    await msg.bot.send_chat_action(msg.chat.id, "typing")

    # Добавляем сообщение пользователя в историю
    add_message(uid, "user", user_text)

    # Получаем полный контекст (system + history)
    messages = get_messages_for_llm(uid)

    # Запрос к LM Studio
    reply = await ask_llm(messages)

    # Сохраняем ответ в историю
    add_message(uid, "assistant", reply)

    # Отправляем ответ (с fallback если HTML не парсится)
    try:
        await msg.answer(reply, parse_mode="HTML")
    except Exception:
        await msg.answer(reply)


# ── Fallback ──────────────────────────────────────────────────────────────

@router.message()
async def fallback(msg: Message):
    await msg.answer("Я понимаю только текст. Напиши что-нибудь! 💬")
