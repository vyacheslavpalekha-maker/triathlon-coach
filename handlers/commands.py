"""Bot command handlers."""

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message

from config import VALID_MODES, VALID_VOICES
from utils.intent import parse_mode_from_text, parse_voice_name

router = Router()

WELCOME_TEXT = (
    "🏊‍♂️🚴‍♂️🏃 <b>Триатлон Коач</b> — ваш персональный тренер!\n\n"
    "Я помогу с:\n"
    "• Тренировочными планами (спринт → Ironman)\n"
    "• Техникой плавания, бега и велосипеда\n"
    "• Питанием и гидратацией\n"
    "• Восстановлением и профилактикой травм\n"
    "• Стратегией на гонку\n\n"
    "<b>Как общаться:</b>\n"
    "📝 Текст — просто напишите вопрос\n"
    "🎤 Голос — запишите голосовое (удобно на тренировке)\n"
    "📸 Фото — отправьте снимок техники для разбора\n\n"
    "<b>Команды:</b>\n"
    "/start — начать\n"
    "/help — справка\n"
    "/mode — режим (text / voice / vision / rag)\n"
    "/voice — выбор голоса для ответов\n"
    "/reset — очистить историю\n"
    "/stats — статистика базы знаний\n\n"
    "Напишите, к какой дистанции готовитесь и какой у вас уровень — подстрою советы под вас!"
)

HELP_TEXT = (
    "📖 <b>Справка — Триатлон Коач</b>\n\n"
    "<b>Режимы</b> (/mode):\n"
    "• text — текстовые ответы (по умолчанию)\n"
    "• voice — все ответы голосом\n"
    "• vision — анализ фото техники\n"
    "• rag — ответы строго из базы знаний\n\n"
    "💡 В режиме text бот тоже подключает базу знаний к вопросам о тренировках.\n\n"
    "<b>Примеры вопросов:</b>\n"
    "• Какой пульс на аэробной тренировке?\n"
    "• Как правильно плавать кролем?\n"
    "• Подготовь план на олимпийку для среднего уровня\n\n"
    "<b>Голос:</b> /voice ash (alloy, echo, nova, shimmer и др.)\n"
    "Или напишите «ответь голосом» — бот отправит голосовое сообщение.\n\n"
    "⚠️ При острой боли или травме — обратитесь к врачу."
)


def register_commands(router_instance: Router, deps: dict) -> None:
    session_manager = deps["session_manager"]
    settings = deps["settings"]
    rag_indexer = deps["rag_indexer"]

    @router_instance.message(Command("start"))
    async def cmd_start(message: Message) -> None:
        session = session_manager.get(message.from_user.id)
        session.mode = settings.bot_mode
        session.voice = settings.default_voice
        await message.answer(WELCOME_TEXT)

    @router_instance.message(Command("help"))
    async def cmd_help(message: Message) -> None:
        await message.answer(HELP_TEXT)

    @router_instance.message(Command("reset"))
    async def cmd_reset(message: Message) -> None:
        session_manager.reset(message.from_user.id)
        await message.answer("🔄 История диалога очищена. Расскажите заново о своих целях!")

    @router_instance.message(Command("mode"))
    async def cmd_mode(message: Message) -> None:
        session = session_manager.get(message.from_user.id)
        current = session.mode or settings.bot_mode
        args = (message.text or "").split(maxsplit=1)
        if len(args) < 2:
            parsed = parse_mode_from_text(message.text or "")
            new_mode = parsed
        else:
            new_mode = args[1].strip().lower()
        if not new_mode:
            await message.answer(
                f"Текущий режим: <b>{current}</b>\n\n"
                f"Использование: /mode text|voice|vision|rag",
            )
            return
        if new_mode not in VALID_MODES:
            await message.answer(f"❌ Неизвестный режим. Доступны: {', '.join(sorted(VALID_MODES))}")
            return
        session.mode = new_mode
        labels = {
            "text": "текстовые ответы",
            "voice": "голосовые ответы",
            "vision": "анализ фото",
            "rag": "база знаний",
        }
        await message.answer(f"✅ Режим изменён: <b>{new_mode}</b> ({labels[new_mode]})")

    @router_instance.message(Command("voice"))
    async def cmd_voice(message: Message) -> None:
        session = session_manager.get(message.from_user.id)
        current = session.voice or settings.default_voice
        args = (message.text or "").split(maxsplit=1)
        if len(args) < 2:
            await message.answer(
                f"Текущий голос: <b>{current}</b>\n\n"
                f"Использование: /voice alloy\n"
                f"Доступны: {', '.join(sorted(VALID_VOICES))}",
            )
            return
        new_voice = args[1].strip().lower()
        if new_voice not in VALID_VOICES:
            await message.answer(f"❌ Неизвестный голос. Доступны: {', '.join(sorted(VALID_VOICES))}")
            return
        session.voice = new_voice
        await message.answer(f"✅ Голос изменён: <b>{new_voice}</b>")

    @router_instance.message(Command("stats"))
    async def cmd_stats(message: Message) -> None:
        stats = rag_indexer.get_stats()
        await message.answer(
            f"📊 <b>База знаний</b>\n\n"
            f"📁 Документов: {stats['documents']}\n"
            f"📄 Фрагментов: {stats['chunks']}\n"
            f"📂 Папка: <code>{stats['documents_dir']}</code>",
        )

    @router_instance.message(F.text.startswith("/"))
    async def cmd_fallback(message: Message) -> None:
        """Handle typos like /Mode/rag."""
        text = message.text or ""
        mode = parse_mode_from_text(text)
        if mode:
            session = session_manager.get(message.from_user.id)
            session.mode = mode
            labels = {
                "text": "текстовые ответы",
                "voice": "голосовые ответы",
                "vision": "анализ фото",
                "rag": "база знаний",
            }
            await message.answer(f"✅ Режим изменён: <b>{mode}</b> ({labels[mode]})")
            return
        await message.answer(
            "❓ Неизвестная команда.\n\n"
            "Доступны: /start /help /mode /voice /reset /stats"
        )
