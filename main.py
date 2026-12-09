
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
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)

bot = None
dp = Dispatcher()


@asynccontextmanager
async def lifespan(app: FastAPI):
    global bot

    validate_config()

    logger.info("MANGA UZ AI V5 ishga tushmoqda...")

    init_db()

    bot = Bot(token=BOT_TOKEN)

    try:
        await bot.delete_webhook(drop_pending_updates=False)

        await bot.get_me()

        polling_task = asyncio.create_task(
            dp.start_polling(
                bot,
                handle_signals=False,
                close_bot_session=False,
            )
        )

        logger.info("Telegram bot ishga tushdi.")

        app.state.polling_task = polling_task

        yield

    finally:
        logger.info("Server to'xtatilmoqda...")

        polling_task = getattr(
            app.state,
            "polling_task",
            None,
        )

        if polling_task:
            await dp.stop_polling()

            try:
                await asyncio.wait_for(
                    polling_task,
                    timeout=15,
                )
            except asyncio.TimeoutError:
                polling_task.cancel()

                try:
                    await polling_task
                except asyncio.CancelledError:
                    pass

        if bot:
            await bot.session.close()
            bot = None


app = FastAPI(
    title="MANGA UZ AI V5",
    version="5.0.0",
    lifespan=lifespan,
)

MINIAPP_DIR = BASE_DIR / "miniapp"

app.mount(
    "/miniapp",
    StaticFiles(
        directory=str(MINIAPP_DIR),
        html=True,
    ),
    name="miniapp",
)


@app.get("/")
async def home():
    return {
        "project": "MANGA UZ AI V5",
        "status": "running",
        "miniapp": "/miniapp/",
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
    }


if __name__ == "__main__":
    port = int(os.getenv("PORT", "10000"))

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        workers=1,
        reload=False,
    )
