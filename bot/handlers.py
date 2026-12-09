import logging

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

logger = logging.getLogger(__name__)

router = Router()


def back_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="⬅️ Bosh menyu",
                    callback_data="home"
                )
            ]
        ]
    )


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

    return InlineKeyboardMarkup(
        inline_keyboard=buttons
    )


@router.message(CommandStart())
async def start_handler(message: Message):
    user = message.from_user

    if not user:
        return

    create_user(
        user_id=user.id,
        username=user.username or "",
        full_name=user.full_name or ""
    )

    await message.answer(
        "🌙 <b>MANGA UZ AI V5</b>\n\n"
        "Manga va manhwa tarjima platformasiga xush kelibsiz!\n\n"
        "Kerakli bo‘limni tanlang:",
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
        reply_markup=back_keyboard(),
        parse_mode="HTML"
    )

    await query.answer()


@router.callback_query(F.data == "balance")
async def balance_handler(query: CallbackQuery):
    balance = get_balance(query.from_user.id)

    await query.message.edit_text(
        "💰 <b>Balans</b>\n\n"
        f"Mavjud coin: <b>{balance}</b>\n\n"
        "Tarjima narxlari administrator tomonidan belgilanadi.",
        reply_markup=back_keyboard(),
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
        "Sozlamalarni boshqarish funksiyalari "
        "keyingi bosqichda ulanadi.",
        reply_markup=back_keyboard(),
        parse_mode="HTML"
    )

    await query.answer()


@router.callback_query(F.data == "help")
async def help_handler(query: CallbackQuery):
    await query.message.edit_text(
        "❓ <b>Yordam</b>\n\n"
        "🖼 Rasm tarjimasi — rasm yuborish.\n"
        "📄 PDF tarjimasi — PDF hujjat yuborish.\n"
        "📚 Manga / Manhwa — kutubxonani ochish.\n"
        "⚙️ Sozlamalar — tarjima sozlamalari.\n\n"
        "Taklif va murojaatlaringizni "
        "administratorga yuborishingiz mumkin.",
        reply_markup=back_keyboard(),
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
        "🖼 <b>Rasm tarjimasi</b>\n\n"
        "Tarjima qilmoqchi bo‘lgan rasmingizni yuboring.",
        parse_mode="HTML"
    )

    await query.answer()


@router.callback_query(F.data == "pdf_translate")
async def pdf_translate_handler(query: CallbackQuery):
    await query.message.answer(
        "📄 <b>PDF tarjimasi</b>\n\n"
        "PDF tarjima moduli ulanmoqda. "
        "Hozircha hujjat yubormang.",
        parse_mode="HTML"
    )

    await query.answer()


@router.callback_query(F.data == "library")
async def library_handler(query: CallbackQuery):
    if WEBAPP_URL.startswith("https://"):
        await query.message.answer(
            "📚 Manga / Manhwa kutubxonasi:",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="🌐 Kutubxonani ochish",
                            web_app=WebAppInfo(url=WEBAPP_URL)
                        )
                    ]
                ]
            )
        )
    else:
        await query.message.answer(
            "📚 Kutubxona Mini App manzili sozlanmagan."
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

    await query.message.edit_text(
        "🛠 <b>Admin panel</b>\n\n"
        f"👥 Foydalanuvchilar: {get_user_count()}\n\n"
        "Admin boshqaruv funksiyalari "
        "keyingi bosqichda ulanadi.",
        reply_markup=back_keyboard(),
        parse_mode="HTML"
    )

    await query.answer()


@router.message(Command("id"))
async def id_handler(message: Message):
    user = message.from_user

    if not user:
        return

    await message.answer(
        f"Sizning Telegram ID: <code>{user.id}</code>",
        parse_mode="HTML"
    )


@router.message(F.photo)
async def photo_handler(message: Message):
    await message.answer(
        "🖼 Rasm qabul qilindi.\n\n"
        "Tarjima xizmati hali ulanmagan. "
        "Keyingi bosqichda API bilan bog‘laymiz."
    )


@router.message(F.document)
async def document_handler(message: Message):
    document = message.document

    if document and document.mime_type == "application/pdf":
        await message.answer(
            "📄 PDF qabul qilindi.\n\n"
            "PDF tarjima xizmati hali ulanmagan."
        )
        return

    await message.answer(
        "Bu hujjat formati hozircha qo‘llab-quvvatlanmaydi."
    )


@router.message()
async def fallback_handler(message: Message):
    await message.answer(
        "Kerakli bo‘limni menyudan tanlang.\n\n"
        "Bosh menyu: /start"
    )
