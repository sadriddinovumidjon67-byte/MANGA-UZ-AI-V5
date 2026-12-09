import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent


def get_env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def get_int(name: str, default: int = 0) -> int:
    value = get_env(name)

    if not value:
        return default

    try:
        return int(value)
    except ValueError:
        raise ValueError(
            f"{name} qiymati butun son bo'lishi kerak."
        )


# TELEGRAM
BOT_TOKEN = get_env("BOT_TOKEN")
OWNER_ID = get_int("OWNER_ID")

# MINI APP
WEBAPP_URL = get_env("WEBAPP_URL")

# DATABASE
DATABASE_PATH = get_env(
    "DATABASE_PATH",
    "database/manga_uz.db"
)

if not Path(DATABASE_PATH).is_absolute():
    DATABASE_PATH = str(BASE_DIR / DATABASE_PATH)

# SHENGORA API
SHENGORA_BASE_URL = get_env(
    "SHENGORA_BASE_URL"
).rstrip("/")

SHENGORA_API_KEY = get_env("SHENGORA_API_KEY")

# AI PROVIDER 1
AI1_API_KEY = get_env("AI1_API_KEY")
AI1_MODEL = get_env("AI1_MODEL")
AI1_BASE_URL = get_env("AI1_BASE_URL").rstrip("/")

# AI PROVIDER 2
AI2_API_KEY = get_env("AI2_API_KEY")
AI2_MODEL = get_env("AI2_MODEL")
AI2_BASE_URL = get_env("AI2_BASE_URL").rstrip("/")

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

ADMIN_IDS = {OWNER_ID} if OWNER_ID else set()


def validate_config():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN kiritilmagan.")

    if OWNER_ID <= 0:
        raise ValueError("OWNER_ID noto'g'ri.")

    if MAX_IMAGE_SIZE_MB <= 0:
        raise ValueError("MAX_IMAGE_SIZE_MB noto'g'ri.")

    if MAX_PDF_SIZE_MB <= 0:
        raise ValueError("MAX_PDF_SIZE_MB noto'g'ri.")
