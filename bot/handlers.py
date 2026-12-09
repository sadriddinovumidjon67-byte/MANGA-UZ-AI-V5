from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo,
)

from config import OWNER_ID, WEBAPP_URL
from database.db import (
    create_user,
    get_balance,
    get_user_count,
)


router = Router()


def main_keyboard(user_id: int):
    buttons = [
        [
            InlineKeyboardButton(
                text="🖼 Rasm tarjimasi",
                callback_data="image_translate"
            ),
            InlineKeyboardButton(
                text="📄 PDF tarjimasi",
                callback_data="pdf_translate"
            )
        ],
        [
            InlineKeyboardButton(
                text="📚 Manga / Manhwa",
                callback_data="library"
            )
        ],
        [
            InlineKeyboardButton(
                text="⚙️ Sozlamalar",
                callback_data="settings"
            ),
            InlineKeyboardButton(
                text="👤 Profil",
                callback_data="profile"
            )
        ],
        [
            InlineKeyboardButton(
                text="💰 Balans",
                callback_data="balance"
            ),
            InlineKeyboardButton(
                text="❓ Yordam",
                callback_data="help"
            )
        ]
    ]

    if WEBAPP_URL.startswith("https://"):
        buttons.insert(
            1,
            [
                InlineKeyboardButton(
                    text="🌐 Mini App",
                    web_app=WebAppInfo(url=WEBAPP_URL)
                )
            ]
        )

    if user_id == OWNER_ID:
        buttons.append([
            InlineKeyboardButton(
                text="🛠 Admin panel",
                callback_data="admin"
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(CommandStart())
async def start_handler(message: Message):
    user = message.from_user

    create_user(
        user_id=user.id,
        username=user.username or "",
        full_name=user.full_name or ""
    )

    text = (
        "🌙 <b>MANGA UZ AI V5</b>\n\n"
        "Manga va manhwa tarjima platformasiga xush kelibsiz!\n\n"
        "Kerakli bo‘limni tanlang:"
    )

    await message.answer(
        text,
        reply_markup=main_keyboard(user.id),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "profile")
async def profile_handler(query: CallbackQuery):
    user = query.from_user
    balance = get_balance(user.id)

    await query.message.edit_text(
        "👤 <b>Profil</b>\n\n"
        f"🆔 ID: <code>{user.id}</code>\n"
        f"👤 Ism: {user.full_name}\n"
        f"💰 Balans: {balance} coin",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="⬅️ Bosh menyu",
                        callback_data="home"
                    )
                ]
            ]
        ),
        parse_mode="HTML"
    )

    await query.answer()


@router.callback_query(F.data == "balance")
async def balance_handler(query: CallbackQuery):
    balance = get_balance(query.from_user.id)

    await query.message.edit_text(
        "💰 <b>Balans</b>\n\n"
        f"Mavjud coin: <b>{balance}</b>\n\n"
        "Coin sarflash narxlari keyingi bosqichda sozlanadi.",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="⬅️ Bosh menyu",
                        callback_data="home"
                    )
                ]
            ]
        ),
        parse_mode="HTML"
    )

    await query.answer()


@router.callback_query(F.data == "settings")
async def settings_handler(query: CallbackQuery):
    await query.message.edit_text(
        "⚙️ <b>Sozlamalar</b>\n\n"
        "🌐 Til: O‘zbekcha\n"
        "🧹 Tozalash sifati: O‘rtacha\n"
        "🔤 Shrift: Standart\n\n"
        "Qo‘shimcha sozlamalar keyingi bosqichda qo‘shiladi.",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="⬅️ Bosh menyu",
                        callback_data="home"
                    )
                ]
            ]
        ),
        parse_mode="HTML"
    )

    await query.answer()


@router.callback_query(F.data == "help")
async def help_handler(query: CallbackQuery):
    await query.message.edit_text(
        "❓ <b>Yordam</b>\n\n"
        "🖼 Rasm tarjimasi — rasm yuborib tarjima oling.\n"
        "📄 PDF tarjimasi — PDF hujjat tarjimasi.\n"
        "📚 Manga / Manhwa — kutubxonani ochish.\n"
        "⚙️ Sozlamalar — tarjima sozlamalari.\n\n"
        "Qo‘shimcha yordam uchun taklif yuborishingiz mumkin.",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="⬅️ Bosh menyu",
                        callback_data="home"
                    )
                ]
            ]
        ),
        parse_mode="HTML"
    )

    await query.answer()


@router.callback_query(F.data == "home")
async def home_handler(query: CallbackQuery):
    await query.message.edit_text(
        "🌙 <b>MANGA UZ AI V5</b>\n\n"
        "Kerakli bo‘limni tanlang:",
        reply_markup=main_keyboard(query.from_user.id),
        parse_mode="HTML"
    )

    await query.answer()


@router.callback_query(F.data == "image_translate")
async def image_translate_handler(query: CallbackQuery):
    await query.message.answer(
        "🖼 Rasm tarjimasi uchun rasmni shu chatga yuboring."
    )
    await query.answer()


@router.callback_query(F.data == "pdf_translate")
async def pdf_translate_handler(query: CallbackQuery):
    await query.message.answer(
        "📄 PDF tarjimasi bo‘limi tayyorlanmoqda."
    )
    await query.answer()


@router.callback_query(F.data == "library")
async def library_handler(query: CallbackQuery):
    await query.message.answer(
        "📚 Manga / Manhwa kutubxonasi Mini App orqali ochiladi."
    )
    await query.answer()


@router.callback_query(F.data == "admin")
async def admin_handler(query: CallbackQuery):
    if query.from_user.id != OWNER_ID:
        await query.answer(
            "Ruxsat yo‘q.",
            show_alert=True
        )
        return

    await query.message.answer(
        "🛠 <b>Admin panel</b>\n\n"
        f"👥 Foydalanuvchilar: {get_user_count()}\n\n"
        "Admin funksiyalari keyingi bosqichda qo‘shiladi.",
        parse_mode="HTML"
    )

    await query.answer()


@router.message(Command("id"))
async def id_handler(message: Message):
    await message.answer(
        f"Sizning Telegram ID: <code>{message.from_user.id}</code>",
        parse_mode="HTML"
    )


@router.message()
async def fallback_handler(message: Message):
    await message.answer(
        "Kerakli bo‘limni menyudan tanlang. /start buyrug‘i bilan "
        "bosh menyuga qaytishingiz mumkin."
    )
