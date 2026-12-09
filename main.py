import asyncio
import logging
import os

import uvicorn

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from aiogram import Bot, Dispatcher

from config import BOT_TOKEN, BASE_DIR, validate_config
from database.db import init_db
from bot.handlers import router


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)

bot = None
dp = Dispatcher()
polling_task = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global bot, polling_task

    validate_config()

    logger.info("MANGA UZ AI V5 ishga tushmoqda...")

    init_db()

    bot = Bot(token=BOT_TOKEN)

    dp.include_router(router)

    polling_task = asyncio.create_task(
        dp.start_polling(bot)
    )

    logger.info("Telegram bot ishga tushdi.")

    yield

    logger.info("Server to'xtatilmoqda...")

    if polling_task:
        polling_task.cancel()

        try:
            await polling_task
        except asyncio.CancelledError:
            pass

    if bot:
        await bot.session.close()


app = FastAPI(
    title="MANGA UZ AI V5",
    version="5.0.0",
    lifespan=lifespan
)


# MINI APP
MINIAPP_DIR = BASE_DIR / "miniapp"

app.mount(
    "/miniapp",
    StaticFiles(directory=str(MINIAPP_DIR), html=True),
    name="miniapp"
)


@app.get("/")
async def home():
    return {
        "project": "MANGA UZ AI V5",
        "status": "running",
        "miniapp": "/miniapp/"
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy"
    }


if __name__ == "__main__":
    port = int(os.getenv("PORT", "10000"))

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port
    )
