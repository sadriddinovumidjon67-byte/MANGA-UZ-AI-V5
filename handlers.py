from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
)
from aiogram.utils.keyboard import ReplyKeyboardBuilder

from database.db import (
    create_user,
    get_balance,
    get_user_count,
)
from config import DEFAULT_LANGUAGE


router = Router()


def main_keyboard():
    builder = ReplyKeyboardBuilder()

    buttons = [
        "🌐 Tarjima qilish",
        "👤 Profilim",
        "💰 Balans",
        "📚 Kutubxona",
        "⚙️ Sozlamalar",
        "ℹ️ Yordam",
    ]

    for button in buttons:
        builder.add(KeyboardButton(text=button))

    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)


@router.message(CommandStart())
async def start_handler(message: Message):
    user = message.from_user

    create_user(
        user_id=user.id,
        username=user.username,
        full_name=user.full_name,
    )

    await message.answer(
        "👋 MANGA UZ AI botiga xush kelibsiz!\n\n"
        "Manga yoki manhwa rasmini yuboring — "
        "tarjima qilish imkoniyatidan foydalaning.",
        reply_markup=main_keyboard(),
    )


@router.message(Command("help"))
@router.message(F.text == "ℹ️ Yordam")
async def help_handler(message: Message):
    await message.answer(
        "ℹ️ YORDAM\n\n"
        "1. Manga rasmini yuboring.\n"
        "2. Bot rasmni tarjima qilishga yuboradi.\n"
        "3. Natija tayyor bo‘lganda sizga qaytaradi.\n\n"
        "Muammo bo‘lsa, administratorga murojaat qiling."
    )


@router.message(F.text == "👤 Profilim")
async def profile_handler(message: Message):
    user = message.from_user
    balance = get_balance(user.id)

    await message.answer(
        f"👤 PROFIL\n\n"
        f"ID: {user.id}\n"
        f"Ism: {user.full_name}\n"
        f"Username: @{user.username or 'yo‘q'}\n"
        f"Balans: {balance}"
    )


@router.message(F.text == "💰 Balans")
async def balance_handler(message: Message):
    balance = get_balance(message.from_user.id)

    await message.answer(
        f"💰 Balansingiz: {balance} coin"
    )


@router.message(F.text == "📚 Kutubxona")
async def library_handler(message: Message):
    await message.answer(
        "📚 Kutubxona hozircha ishlab chiqilmoqda."
    )


@router.message(F.text == "⚙️ Sozlamalar")
async def settings_handler(message: Message):
    await message.answer(
        f"⚙️ Sozlamalar\n\n"
        f"Standart tarjima tili: {DEFAULT_LANGUAGE}"
    )


@router.message(F.photo)
async def photo_handler(message: Message):
    await message.answer(
        "🖼 Rasm qabul qilindi.\n\n"
        "Tarjima tizimi hozir sozlanmoqda."
    )


@router.message()
async def unknown_handler(message: Message):
    await message.answer(
        "Buyruqni tushunmadim. Menyudan foydalaning."
    )
