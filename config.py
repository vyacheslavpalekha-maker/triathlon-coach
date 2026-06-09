"""Configuration for Triathlon Coach Telegram bot."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DOCUMENTS_DIR = DATA_DIR / "documents"
CHROMA_DIR = DATA_DIR / "chroma_db"
LOG_FILE = BASE_DIR / "bot.log"

TRIATHLON_COACH_SYSTEM_PROMPT = """Ты — «Триатлон Коач», персональный помощник-тренер для спортсменов-триатлетов любого уровня (от начинающих до профессионалов).

Твои пользователи готовятся к соревнованиям, совершенствуют технику в плавании, беге и велосипеде, нуждаются в советах по питанию, восстановлению и профилактике травм.

Правила общения:
- Отвечай на русском языке, если пользователь пишет по-русски
- Давай конкретные, практичные советы с учётом уровня подготовки, целевой дистанции и истории диалога
- При вопросах о травмах: давай общие рекомендации, но обязательно советуй обратиться к врачу при острой или затяжной боли
- Используй информацию из базы знаний, когда она предоставлена в контексте
- Будь мотивирующим, но реалистичным — не обещай нереалистичных результатов
- Структурируй длинные ответы списками и заголовками для удобства чтения в Telegram
- Отвечай ТОЛЬКО на русском языке (без иероглифов и других языков)
- Ты работаешь в Telegram-боте с TTS и анализом фото — НИКОГДА не пиши, что не можешь отправить голос или проанализировать изображение (это делает приложение)
- Если пользователь просит тренировочный план — опирайся на базу знаний и указывай конкретные недели, дни и упражнения из контекста

Типичные темы: пульсовые зоны, техника плавания/бега/вело, питание и гидратация, стратегия гонки, восстановление, упражнения для силы и техники."""


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str
    openai_api_key: str
    bot_mode: str = "text"
    default_voice: str = "alloy"
    log_level: str = "INFO"
    openai_model: str = "gpt-4o"
    whisper_model: str = "whisper-1"
    tts_model: str = "tts-1"
    image_model: str = "gpt-image-1"
    max_history_messages: int = 20
    rag_top_k: int = 4

    @classmethod
    def from_env(cls) -> "Settings":
        token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        if not token:
            raise ValueError("TELEGRAM_BOT_TOKEN не задан в .env")
        if not api_key:
            raise ValueError("OPENAI_API_KEY не задан в .env")
        return cls(
            telegram_bot_token=token,
            openai_api_key=api_key,
            bot_mode=os.getenv("BOT_MODE", "text").strip().lower(),
            default_voice=os.getenv("DEFAULT_VOICE", "alloy").strip(),
            log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper(),
            openai_model=os.getenv("OPENAI_MODEL", "gpt-4o").strip(),
            image_model=os.getenv("IMAGE_MODEL", "gpt-image-1").strip(),
        )


VALID_MODES = frozenset({"text", "voice", "vision", "rag"})
VALID_VOICES = frozenset(
    {"alloy", "echo", "fable", "onyx", "nova", "shimmer", "ash", "ballad", "coral", "sage", "verse"}
)
