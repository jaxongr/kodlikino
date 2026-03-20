"""
Kodli Kino Bot + Web Dashboard
Ikkalasini bir vaqtda ishga tushiradi
"""
import asyncio
import logging
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties

from config import BOT_TOKEN, WEB_PORT
from database.db import init_db
from handlers.start import router as start_router
from handlers.user import router as user_router
from handlers.admin import router as admin_router
from web.app import create_app

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def main():
    # Database init
    await init_db()
    logger.info("Database tayyor!")

    # Bot
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode="HTML")
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(start_router)
    dp.include_router(admin_router)
    dp.include_router(user_router)

    me = await bot.get_me()
    logger.info(f"Bot: @{me.username} ({me.full_name})")

    # Web dashboard
    webapp = create_app()
    runner = web.AppRunner(webapp)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", WEB_PORT)
    await site.start()
    logger.info(f"Web Dashboard: http://localhost:{WEB_PORT}")

    # Bot polling
    logger.info("Bot ishga tushdi! Ctrl+C bilan to'xtatish mumkin.")
    try:
        await dp.start_polling(bot)
    finally:
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
