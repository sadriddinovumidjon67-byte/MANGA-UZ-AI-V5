import asyncio
import logging
import os
from contextlib import asynccontextmanager

import uvicorn
from aiogram import Bot, Dispatcher
from fastapi import FastAPI

from config import BOT_TOKEN, validate_config
from database.db import init_db
from bot.handlers import router


# LOGGING
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


# BOT
bot = None
dp = Dispatcher()
polling_task = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global bot, polling_task

    validate_config()

    logger.info("MANGA UZ AI V5 ishga tushmoqda...")

    # Database
    init_db()

    # Telegram bot
    bot = Bot(token=BOT_TOKEN)
    dp.include_router(router)

    # Polling
    polling_task = asyncio.create_task(
        dp.start_polling(bot)
    )

    logger.info("Bot ishga tushdi.")

    yield

    # To'xtatish
    logger.info("Bot to'xtatilmoqda...")

    if polling_task:
        polling_task.cancel()

        try:
            await polling_task
        except asyncio.CancelledError:
            pass

    if bot:
        await bot.session.close()

    logger.info("Bot to'xtatildi.")


# FASTAPI
app = FastAPI(
    title="MANGA UZ AI V5",
    version="5.0.0",
    lifespan=lifespan
)


@app.get("/")
async def home():
    return {
        "project": "MANGA UZ AI V5",
        "status": "running"
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy"
    }


# SERVER
if __name__ == "__main__":
    port = int(os.getenv("PORT", "10000"))

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port
    )
