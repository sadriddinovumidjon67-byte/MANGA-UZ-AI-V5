import logging
import base64
import asyncio

from io import BytesIO

from aiogram import Router, F
from aiogram.types import (
    Message,
    CallbackQuery,
    ReplyKeyboardMarkup,
    KeyboardButton,
    BufferedInputFile,
)
from aiogram.filters import Command

from config import OWNER_ID, WEBAPP_URL, DEFAULT_LANGUAGE, MAX_IMAGE_SIZE_MB
from database.db import (
    create_user,
    get_balance,
    get_user_count,
)
from core.shengora_api import ShengoraAPI, ShengoraAPIError
from core.image_processor import prepare_image

router = Router()
logger = logging.getLogger(__name__)


def main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🌐 Tarjima qilish")],
            [KeyboardButton(text="📚 Kutubxona"), KeyboardButton(text="👤 Profil")],
            [KeyboardButton(text="⚙️ Sozlamalar"), KeyboardButton(text="💰 Balans")],
            [KeyboardButton(text="❓ Yordam")],
        ],
        resize_keyboard=True,
    )


@router.message(Command("start"))
async def start_handler(message: Message):
    user = message.from_user

    create_user(
        user_id=user.id,
        username=user.username,
        full_name=user.full_name,
    )

    await message.answer(
        f"Salom, {user.first_name}!\n\n"
        "MANGA UZ AI V5 botiga xush kelibsiz.\n"
        "Manga yoki manhwa rasmini yuboring — tarjima qilamiz.",
        reply_markup=main_keyboard(),
    )


@router.message(Command("id"))
async def id_handler(message: Message):
    await message.answer(f"Telegram ID: {message.from_user.id}")


@router.message(F.text == "👤 Profil")
async def profile_handler(message: Message):
    user = message.from_user
    balance = get_balance(user.id)

    await message.answer(
        f"👤 Profil\n\n"
        f"Ism: {user.full_name}\n"
        f"ID: {user.id}\n"
        f"Balans: {balance}"
    )


@router.message(F.text == "💰 Balans")
async def balance_handler(message: Message):
    balance = get_balance(message.from_user.id)
    await message.answer(f"💰 Balansingiz: {balance}")


@router.message(F.text == "⚙️ Sozlamalar")
async def settings_handler(message: Message):
    await message.answer(
        "⚙️ Sozlamalar\n\n"
        f"Standart tarjima tili: {DEFAULT_LANGUAGE}\n"
        "Hozircha qo'shimcha sozlamalar ishlab chiqilmoqda."
    )


@router.message(F.text == "❓ Yordam")
async def help_handler(message: Message):
    await message.answer(
        "❓ Yordam\n\n"
        "1. Manga yoki manhwa sahifasini rasm qilib yuboring.\n"
        "2. Bot rasmni tarjima qiladi.\n"
        "3. Tarjima qilingan rasmni sizga qaytaradi.\n\n"
        "Qo'llab-quvvatlanadigan formatlar: JPEG va PNG."
    )


@router.message(F.text == "📚 Kutubxona")
async def library_handler(message: Message):
    await message.answer(
        "📚 Kutubxona\n\n"
        "Manga va manhwa kutubxonasi tez orada ishga tushadi."
    )


@router.message(F.text == "🌐 Tarjima qilish")
async def translate_info_handler(message: Message):
    await message.answer(
        "Tarjima qilish uchun manga yoki manhwa rasmini yuboring."
    )


@router.message(F.photo)
async def photo_handler(message: Message):
    status = await message.answer("⏳ Rasm qabul qilindi. Tekshirilmoqda...")

    try:
        photo = message.photo[-1]

        if photo.file_size and photo.file_size > MAX_IMAGE_SIZE_MB * 1024 * 1024:
            await status.edit_text(
                f"❌ Rasm hajmi {MAX_IMAGE_SIZE_MB} MB dan oshmasligi kerak."
            )
            return

        file_info = await message.bot.get_file(photo.file_id)

        image_stream = BytesIO()

        await message.bot.download_file(
            file_info.file_path,
            destination=image_stream,
        )

        image_bytes = image_stream.getvalue()

        if not image_bytes:
            await status.edit_text("❌ Rasmni yuklab olib bo'lmadi.")
            return

        image_data = prepare_image(image_bytes)

        api = ShengoraAPI()

        await status.edit_text("🌐 Rasm AI orqali tarjima qilinmoqda...")

        result = await api.translate(
            image_base64=image_data.base64_data,
            target_lang=DEFAULT_LANGUAGE,
            mime_type=image_data.mime_type,
            return_regions=True,
        )

        if result.get("ok") is not True:
            await status.edit_text(
                "❌ API tarjimani muvaffaqiyatli bajarmadi."
            )
            return

        translated_base64 = result.get("image_base64")

        if not translated_base64:
            await status.edit_text(
                "❌ API javobida tarjima qilingan rasm topilmadi."
            )
            return

        try:
            translated_bytes = base64.b64decode(
                translated_base64,
                validate=True,
            )
        except Exception:
            await status.edit_text(
                "❌ API qaytargan rasm ma'lumoti noto'g'ri."
            )
            return

        mime_type = result.get("mime_type", "image/png")

        if mime_type == "image/jpeg":
            filename = "translated.jpg"
        else:
            filename = "translated.png"

        caption = (
            "✅ Tarjima tayyor!\n\n"
            f"💳 Sarflangan kredit: {result.get('credits_used', 'N/A')}\n"
            f"💰 Qolgan kredit: {result.get('credits_remaining', 'N/A')}\n"
            f"⏱ Vaqt: {result.get('processing_time_sec', 'N/A')} soniya"
        )

        translated_file = BufferedInputFile(
            translated_bytes,
            filename=filename,
        )

        await message.answer_document(
            document=translated_file,
            caption=caption,
        )

        await status.delete()

    except ShengoraAPIError as error:
        logger.warning("Shengora API xatosi: %s", error)
        await status.edit_text(f"❌ Tarjima xatosi: {error}")

    except Exception:
        logger.exception("Rasm tarjimasida kutilmagan xato.")
        await status.edit_text(
            "❌ Kutilmagan xatolik yuz berdi. Keyinroq urinib ko'ring."
        )


@router.message(F.document)
async def document_handler(message: Message):
    document = message.document

    if document.mime_type == "application/pdf":
        await message.answer(
            "📄 PDF qabul qilindi.\n"
            "PDF tarjimasi keyingi bosqichda ulanadi."
        )
        return

    if document.mime_type and document.mime_type.startswith("image/"):
        await message.answer(
            "🖼 Iltimos, rasmni oddiy Telegram rasmi sifatida yuboring."
        )
        return

    await message.answer(
        "❌ Hozircha faqat rasm va PDF fayllar qabul qilinadi."
    )


@router.message(F.text)
async def fallback_handler(message: Message):
    await message.answer(
        "Menyudan kerakli bo'limni tanlang yoki manga rasmini yuboring.",
        reply_markup=main_keyboard(),
    )
