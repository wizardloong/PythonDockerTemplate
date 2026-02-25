import asyncio
import logging
from pathlib import Path
import os

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from app.config import settings
from app.interfaces.telegram.handlers import setup_handlers

logger = logging.getLogger(__name__)


async def main():
    """
    Entrypoint for the Telegram bot.
    Sets up logging, bot, dispatcher and handlers.
    """

    # =========================
    # Настройка логирования
    # =========================
    log_dir = settings.LOG_DIR
    log_dir.mkdir(parents=True, exist_ok=True)

    log_file = log_dir / "app.log"

    log_level = logging.DEBUG if settings.DEBUG else logging.INFO

    logging.basicConfig(
        level=log_level,
        format=settings.LOGGING_FORMAT,
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )

    # =========================
    # Инициализация бота
    # =========================
    bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
    dp = Dispatcher(bot=bot, storage=MemoryStorage())

    setup_handlers(dp)
    logger.info('Telegram handlers setup complete.')

    # Удаляем старые вебхуки
    await bot.delete_webhook(drop_pending_updates=True)

    logger.info('Starting polling...')
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()
        logger.info('Bot shutdown complete.')


if __name__ == "__main__":
    asyncio.run(main())