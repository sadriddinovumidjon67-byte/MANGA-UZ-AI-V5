
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent


def get_env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def get_int(name: str, default: int) -> int:
    value = get_env(name)

    if not value:
        return default

    try:
        return int(value)
    except ValueError as error:
        raise ValueError(
            f"{name} qiymati butun son bo'lishi kerak."
        ) from error


# TELEGRAM
BOT_TOKEN = get_env("BOT_TOKEN")
OWNER_ID = get_int("OWNER_ID", 0)

# MINI APP
WEBAPP_URL = get_env("WEBAPP_URL")

# DATABASE
DATABASE_PATH = get_env(
    "DATABASE_PATH",
    "database/manga_uz.db"
)

if not Path(DATABASE_PATH).is_absolute():
    DATABASE_PATH = str(BASE_DIR / DATABASE_PATH)


# AI PROVIDER 1 — GEMINI
GEMINI_API_KEY = get_env("GEMINI_API_KEY")
GEMINI_MODEL = get_env(
    "GEMINI_MODEL",
    "gemini-2.5-flash"
)

# AI PROVIDER 2 — OPENAI
OPENAI_API_KEY = get_env("OPENAI_API_KEY")
OPENAI_MODEL = get_env(
    "OPENAI_MODEL",
    "gpt-4.1-mini"
)


# TRANSLATION
DEFAULT_LANGUAGE = get_env(
    "DEFAULT_LANGUAGE",
    "uz"
)

MAX_IMAGE_SIZE_MB = get_int(
    "MAX_IMAGE_SIZE_MB",
    20
)

MAX_PDF_SIZE_MB = get_int(
    "MAX_PDF_SIZE_MB",
    50
)

MAX_PDF_PAGES = get_int(
    "MAX_PDF_PAGES",
    500
)

PDF_CONFIRM_THRESHOLD = get_int(
    "PDF_CONFIRM_THRESHOLD",
    10
)

AI_TIMEOUT = get_int(
    "AI_TIMEOUT",
    180
)

ADMIN_IDS = {OWNER_ID} if OWNER_ID > 0 else set()


def validate_config():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN kiritilmagan.")

    if OWNER_ID <= 0:
        raise ValueError("OWNER_ID noto'g'ri.")

    if not GEMINI_API_KEY and not OPENAI_API_KEY:
        raise ValueError(
            "Kamida bitta AI API kaliti kiritilishi kerak."
        )

    if MAX_IMAGE_SIZE_MB <= 0:
        raise ValueError("MAX_IMAGE_SIZE_MB noto'g'ri.")

    if MAX_PDF_SIZE_MB <= 0:
        raise ValueError("MAX_PDF_SIZE_MB noto'g'ri.")

    if MAX_PDF_PAGES <= 0 or MAX_PDF_PAGES > 500:
        raise ValueError("MAX_PDF_PAGES 1 dan 500 gacha bo'lishi kerak.")

    if PDF_CONFIRM_THRESHOLD <= 0:
        raise ValueError("PDF_CONFIRM_THRESHOLD noto'g'ri.")

    if AI_TIMEOUT < 30:
        raise ValueError("AI_TIMEOUT kamida 30 soniya bo'lishi kerak.")

