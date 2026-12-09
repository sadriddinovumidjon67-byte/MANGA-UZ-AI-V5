
import asyncio
import io
import logging

from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    BufferedInputFile,
)

from database.db import (
    create_user,
    get_balance,
    get_user_count,
)

from config import (
    DEFAULT_LANGUAGE,
    MAX_IMAGE_SIZE_MB,
)

from core.ai_router import (
    translate_image,
    AITranslationError,
)

from core.image_processor import (
    prepare_image,
    render_translated_image,
    ImageProcessingError,
)


router = Router()
logger = logging.getLogger(__name__)


def main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🌐 Tarjima qilish"),
                KeyboardButton(text="👤 Profilim"),
            ],
            [
                KeyboardButton(text="💰 Balans"),
                KeyboardButton(text="📚 Kutubxona"),
            ],
            [
                KeyboardButton(text="⚙️ Sozlamalar"),
                KeyboardButton(text="ℹ️ Yordam"),
            ],
        ],
        resize_keyboard=True,
    )


@router.message(CommandStart())
async def start_handler(message: Message):
    user = message.from_user

    create_user(
        user_id=user.id,
        username=user.username,
        full_name=user.full_name,
    )

    await message.answer(
        "👋 MANGA UZ AI V5 ga xush kelibsiz!\n\n"
        "🌐 Bu yerda manga va manhwa sahifalarini "
        "o‘zbek tiliga tarjima qilishingiz mumkin.\n\n"
        "📸 Sahifa rasmini yuboring.\n"
        "✨ AI matnlarni aniqlaydi va tarjima qilingan "
        "sahifani sizga qaytaradi.\n\n"
        "📄 PDF tarjimasi ham keyingi bosqichda ulanadi.\n\n"
        "Boshlash uchun rasm yuboring yoki menyudan foydalaning.",
        reply_markup=main_keyboard(),
    )


@router.message(Command("help"))
@router.message(F.text == "ℹ️ Yordam")
async def help_handler(message: Message):
    await message.answer(
        "ℹ️ **MANGA UZ AI — YORDAM**\n\n"
        "📸 **Rasm tarjimasi**\n"
        "1. Manga yoki manhwa sahifasini yuboring.\n"
        "2. AI matnlarni aniqlaydi.\n"
        "3. Matnlar o‘zbek tiliga tarjima qilinadi.\n"
        "4. Tarjima qilingan rasm sizga qaytariladi.\n\n"
        f"📦 Rasm hajmi: {MAX_IMAGE_SIZE_MB} MB gacha.\n\n"
        "⚠️ Natija rasmning murakkabligiga qarab farq qilishi mumkin.",
        parse_mode="Markdown",
    )


@router.message(F.text == "🌐 Tarjima qilish")
async def translate_menu_handler(message: Message):
    await message.answer(
        "🌐 **TARJIMA MARKAZI**\n\n"
        "📸 Tarjima qilmoqchi bo‘lgan manga yoki manhwa "
        "sahifasini shu chatga yuboring.\n\n"
        "✨ AI rasmni tahlil qiladi, matnlarni o‘zbekchaga "
        "o‘giradi va natijani qaytaradi.\n\n"
        f"📦 Maksimal rasm hajmi: {MAX_IMAGE_SIZE_MB} MB.",
        parse_mode="Markdown",
    )


@router.message(F.text == "👤 Profilim")
async def profile_handler(message: Message):
    user = message.from_user
    balance = get_balance(user.id)

    await message.answer(
        "👤 **PROFILINGIZ**\n\n"
        f"🆔 ID: `{user.id}`\n"
        f"📛 Ism: {user.full_name}\n"
        f"🔗 Username: @{user.username or 'yo‘q'}\n"
        f"💰 Balans: {balance} coin",
        parse_mode="Markdown",
    )


@router.message(F.text == "💰 Balans")
async def balance_handler(message: Message):
    balance = get_balance(message.from_user.id)

    await message.answer(
        f"💰 **BALANS**\n\n"
        f"Hisobingizda: **{balance} coin**",
        parse_mode="Markdown",
    )


@router.message(F.text == "📚 Kutubxona")
async def library_handler(message: Message):
    await message.answer(
        "📚 **KUTUBXONA**\n\n"
        "Bu bo‘limda tarjima qilingan sahifalar va "
        "asarlaringiz tarixi saqlanishi rejalashtirilgan.\n\n"
        "Bo‘lim keyingi bosqichda ulanadi."
    )


@router.message(F.text == "⚙️ Sozlamalar")
async def settings_handler(message: Message):
    await message.answer(
        "⚙️ **SOZLAMALAR**\n\n"
        f"🌍 Hozirgi standart tarjima tili: {DEFAULT_LANGUAGE}\n\n"
        "Til tanlash funksiyasi keyingi bosqichda ulanadi."
    )


@router.message(F.photo)
async def photo_handler(message: Message):
    photo = message.photo[-1]

    if photo.file_size and photo.file_size > MAX_IMAGE_SIZE_MB * 1024 * 1024:
        await message.answer(
            f"📦 Rasm hajmi {MAX_IMAGE_SIZE_MB} MB dan oshmasligi kerak."
        )
        return

    status = await message.answer(
        "📥 **Rasm qabul qilindi!**\n\n"
        "🔍 Rasm tekshirilmoqda...",
        parse_mode="Markdown",
    )

    try:
        buffer = io.BytesIO()

        await message.bot.download(
            photo.file_id,
            destination=buffer,
        )

        image_bytes = buffer.getvalue()

        image_data = prepare_image(image_bytes)

        await status.edit_text(
            "🧠 **AI sahifani tahlil qilmoqda...**\n\n"
            "🔎 Matnlar aniqlanmoqda va o‘zbek tiliga tarjima qilinmoqda.\n"
            "⏳ Biroz kuting...",
            parse_mode="Markdown",
        )

        result = await translate_image(
            image_bytes,
            image_data.mime_type,
        )

        if not result["texts"]:
            await status.edit_text(
                "🔍 Bu sahifada tarjima qilinadigan matn topilmadi.\n\n"
                "📸 Iltimos, matnlari aniqroq ko‘rinadigan rasm yuboring."
            )
            return

        await status.edit_text(
            f"✍️ **{result['count']} ta matn aniqlandi!**\n\n"
            "🎨 Tarjima sahifaga joylashtirilmoqda...",
            parse_mode="Markdown",
        )

        translated_image = await asyncio.to_thread(
            render_translated_image,
            image_bytes,
            result["texts"],
        )

        output_file = BufferedInputFile(
            translated_image,
            filename="manga_uz_translated.png",
        )

        await status.delete()

        caption = (
            "🇺🇿 **O‘zbekcha tarjima tayyor!**\n\n"
            f"📝 Aniqlangan matnlar: {result['count']}\n"
            f"🤖 AI: {result['provider']}\n\n"
            "✨ Yana sahifa tarjima qilish uchun rasm yuboring."
        )

        if len(translated_image) <= 10 * 1024 * 1024:
            await message.answer_photo(
                photo=output_file,
                caption=caption,
                parse_mode="Markdown",
            )
        else:
            await message.answer_document(
                document=output_file,
                caption=caption,
                parse_mode="Markdown",
            )

    except (ImageProcessingError, AITranslationError) as error:
        logger.warning("Tarjima bajarilmadi: %s", error)

        await status.edit_text(
            "❌ **Tarjima bajarilmadi.**\n\n"
            f"Sabab: {error}\n\n"
            "📸 Boshqa rasm yuborib qayta urinib ko‘ring.",
            parse_mode="Markdown",
        )

    except Exception:
        logger.exception("Rasm tarjimasida kutilmagan xatolik.")

        try:
            await status.edit_text(
                "⚠️ Tarjima vaqtida texnik xatolik yuz berdi.\n\n"
                "Iltimos, birozdan keyin qayta urinib ko‘ring."
            )
        except Exception:
            await message.answer(
                "⚠️ Tarjima vaqtida texnik xatolik yuz berdi."
            )


@router.message()
async def unknown_handler(message: Message):
    await message.answer(
        "🤔 Xabaringizni tushunmadim.\n\n"
        "📸 Tarjima uchun manga rasmini yuboring "
        "yoki quyidagi menyudan foydalaning.",
        reply_markup=main_keyboard(),

        from bot.pdf_handler import router as pdf_router

router.include_router(pdf_router)
    )
