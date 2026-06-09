"""Bot initialization and dependency wiring."""

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import Settings
from handlers import commands, media, messages
from rag.indexer import RAGIndexer
from rag.retriever import RAGRetriever
from services.image_service import ImageGenerationService
from services.openai_service import OpenAIService
from services.stt_service import STTService
from services.tts_service import TTSService
from utils.memory import SessionManager


def create_bot(settings: Settings) -> tuple[Bot, Dispatcher, dict]:
    bot = Bot(
        token=settings.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    session_manager = SessionManager()
    openai_service = OpenAIService(settings)
    stt_service = STTService(settings)
    tts_service = TTSService(settings)
    image_service = ImageGenerationService(settings)
    rag_indexer = RAGIndexer(settings)
    rag_retriever = RAGRetriever(rag_indexer)

    deps = {
        "settings": settings,
        "session_manager": session_manager,
        "openai_service": openai_service,
        "stt_service": stt_service,
        "tts_service": tts_service,
        "image_service": image_service,
        "rag_indexer": rag_indexer,
        "rag_retriever": rag_retriever,
    }

    commands.register_commands(commands.router, deps)
    messages.register_messages(messages.router, deps)
    media.register_media(media.router, deps)

    dp.include_router(commands.router)
    dp.include_router(messages.router)
    dp.include_router(media.router)

    return bot, dp, deps
