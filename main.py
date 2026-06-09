"""Entry point for Triathlon Coach Telegram bot."""

import asyncio
import logging

from bot import create_bot
from config import Settings
from utils.logger import setup_logging


async def main() -> None:
    settings = Settings.from_env()
    logger = setup_logging(settings.log_level)
    logger.info("Starting Triathlon Coach bot...")

    bot, dp, deps = create_bot(settings)
    rag_indexer = deps["rag_indexer"]

    try:
        logger.info("Building knowledge base index...")
        rag_indexer.build_index()
        stats = rag_indexer.get_stats()
        logger.info("Knowledge base: %d docs, %d chunks", stats["documents"], stats["chunks"])
    except Exception:
        logger.exception("Failed to build RAG index — bot will run without knowledge base")

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
