
import asyncio
import logging

from aiogram import Router, F
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    BufferedInputFile,
)

from config import (
    MAX_PDF_SIZE_MB,
    MAX_PDF_PAGES,
    PDF_CONFIRM_THRESHOLD,
)

from core.pdf_processor import (
    open_pdf,
    get_pdf_info,
    get_pdf_page_sizes,
    render_pdf_page,
    create_pdf_from_images,
    PDFProcessingError,
)

from core.image_processor import (
    prepare_image,
    render_translated_image,
)

from core.ai_router import translate_image

logger = logging.getLogger(__name__)

router = Router()

# Tasdiq kutilayotgan PDF fayllar
pending_pdfs = {}


def confirmation_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Tarjimani boshlash",
                    callback_data="pdf_confirm",
                ),
                InlineKeyboardButton(
                    text="❌ Bekor qilish",
                    callback_data="pdf_cancel",
                ),
            ]
        ]
    )


async def process_pdf(
    message: Message,
    pdf_bytes: bytes,
    page_count: int,
    status: Message,
):
    translated_pages = []

    try:
        page_sizes = await asyncio.to_thread(
            get_pdf_page_sizes,
            pdf_bytes,
        )

        for page_number in range(page_count):
            page_index = page_number + 1

            await status.edit_text(
                "🧠 **PDF tarjima qilinmoqda**\n\n"
                f"📄 Jarayon: {page_index}/{page_count} sahifa\n"
                "🔍 Sahifa tahlil qilinmoqda...",
                parse_mode="Markdown",
            )

            page_image = await asyncio.to_thread(
                render_pdf_page,
                pdf_bytes,
                page_number,
                150,
            )

            image_data = await asyncio.to_thread(
                prepare_image,
                page_image,
            )

            result = await translate_image(
                page_image,
                image_data.mime_type,
            )

            if result["texts"]:
                translated_page = await asyncio.to_thread(
                    render_translated_image,
                    page_image,
                    result["texts"],
                )
            else:
                # Matn topilmagan sahifa asl ko'rinishda qoladi.
                translated_page = page_image

            translated_pages.append(translated_page)

            if page_index % 5 == 0 or page_index == page_count:
                await status.edit_text(
                    "✨ **Tarjima davom etmoqda**\n\n"
                    f"📚 Tayyor: {page_index}/{page_count} sahifa\n"
                    "⏳ Iltimos, kuting...",
                    parse_mode="Markdown",
                )

        await status.edit_text(
            "📦 **Yangi PDF yig'ilmoqda...**\n\n"
            "Tarjima qilingan sahifalar birlashtirilmoqda.",
            parse_mode="Markdown",
        )

        output_pdf = await asyncio.to_thread(
            create_pdf_from_images,
            translated_pages,
            page_sizes,
        )

        output_file = BufferedInputFile(
            output_pdf,
            filename="manga_uz_translated.pdf",
        )

        await status.delete()

        await message.answer_document(
            document=output_file,
            caption=(
                "🇺🇿 **PDF tarjimasi tayyor!**\n\n"
                f"📚 Sahifalar: {page_count}\n"
                "✨ Tarjima qilingan PDF fayl ilova qilindi."
            ),
            parse_mode="Markdown",
        )

    except asyncio.CancelledError:
        raise

    except Exception as error:
        logger.exception("PDF tarjimasida xatolik.")

        try:
            await status.edit_text(
                "❌ **PDF tarjimasini bajarib bo'lmadi.**\n\n"
                "Sabab: texnik xatolik yoki AI xizmatidagi muammo.\n"
                "Boshqa PDF bilan qayta urinib ko'ring.",
                parse_mode="Markdown",
            )
        except Exception:
            await message.answer(
                "❌ PDF tarjimasida xatolik yuz berdi."
            )


@router.message(F.document)
async def pdf_handler(message: Message):
    document = message.document

    if not document:
        return

    if (
        document.mime_type != "application/pdf"
        and not document.file_name.lower().endswith(".pdf")
    ):
        return

    max_size = MAX_PDF_SIZE_MB * 1024 * 1024

    if document.file_size and document.file_size > max_size:
        await message.answer(
            f"📦 PDF hajmi {MAX_PDF_SIZE_MB} MB dan oshmasligi kerak."
        )
        return

    status = await message.answer(
        "📥 **PDF qabul qilindi.**\n\n"
        "🔍 Fayl tekshirilmoqda...",
        parse_mode="Markdown",
    )

    try:
        from io import BytesIO

        buffer = BytesIO()

        await message.bot.download(
            document.file_id,
            destination=buffer,
        )

        pdf_bytes = buffer.getvalue()

        info = await asyncio.to_thread(
            get_pdf_info,
            pdf_bytes,
        )

        page_count = info["page_count"]

        if page_count > MAX_PDF_PAGES:
            await status.edit_text(
                f"❌ PDF {MAX_PDF_PAGES} sahifadan oshmasligi kerak."
            )
            return

        if page_count > PDF_CONFIRM_THRESHOLD:
            pending_pdfs[message.from_user.id] = (
                message,
                pdf_bytes,
                page_count,
            )

            await status.edit_text(
                "📚 **PDF tekshirildi!**\n\n"
                f"📄 Sahifalar soni: {page_count}\n"
                f"📦 Fayl hajmi: {len(pdf_bytes) / (1024 * 1024):.1f} MB\n\n"
                "⚠️ Katta PDF tarjimasi ko'proq vaqt va AI resurslarini talab qiladi.\n\n"
                "Davom etishni tasdiqlaysizmi?",
                reply_markup=confirmation_keyboard(),
                parse_mode="Markdown",
            )
            return

        await process_pdf(
            message,
            pdf_bytes,
            page_count,
            status,
        )

    except PDFProcessingError as error:
        await status.edit_text(
            f"❌ PDF xatosi: {error}"
        )

    except Exception:
        logger.exception("PDF qabul qilishda xatolik.")

        await status.edit_text(
            "⚠️ PDF faylni tekshirishda xatolik yuz berdi."
        )


@router.callback_query(F.data == "pdf_confirm")
async def confirm_pdf(callback: CallbackQuery):
    user_id = callback.from_user.id
    pending = pending_pdfs.pop(user_id, None)

    if not pending:
        await callback.answer(
            "PDF topilmadi yoki tasdiqlash muddati tugagan.",
            show_alert=True,
        )
        return

    message, pdf_bytes, page_count = pending

    await callback.answer("Tarjima boshlanmoqda...")

    status = await callback.message.answer(
        "🚀 **PDF tarjimasi boshlandi!**",
        parse_mode="Markdown",
    )

    await process_pdf(
        message,
        pdf_bytes,
        page_count,
        status,
    )


@router.callback_query(F.data == "pdf_cancel")
async def cancel_pdf(callback: CallbackQuery):
    pending_pdfs.pop(callback.from_user.id, None)

    await callback.answer("Tarjima bekor qilindi.")

    await callback.message.edit_text(
        "❌ PDF tarjimasi bekor qilindi."
    )
