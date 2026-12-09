import fitz

from config import MAX_PDF_SIZE_MB


class PDFProcessingError(Exception):
    pass


def open_pdf(pdf_bytes: bytes):
    """PDF faylni tekshiradi va ochadi."""

    if not pdf_bytes:
        raise PDFProcessingError("PDF fayl bo'sh.")

    max_size = MAX_PDF_SIZE_MB * 1024 * 1024

    if len(pdf_bytes) > max_size:
        raise PDFProcessingError(
            f"PDF hajmi {MAX_PDF_SIZE_MB} MB dan katta."
        )

    try:
        document = fitz.open(
            stream=pdf_bytes,
            filetype="pdf"
        )

        if document.is_encrypted:
            document.close()
            raise PDFProcessingError(
                "Parol bilan himoyalangan PDF qo'llab-quvvatlanmaydi."
            )

        if document.page_count == 0:
            document.close()
            raise PDFProcessingError(
                "PDF ichida sahifalar topilmadi."
            )

        if document.page_count > 500:
            document.close()
            raise PDFProcessingError(
                "PDF 500 sahifadan oshmasligi kerak."
            )

        return document

    except PDFProcessingError:
        raise

    except Exception as error:
        raise PDFProcessingError(
            "PDF faylni ochib bo'lmadi."
        ) from error


def get_pdf_info(pdf_bytes: bytes) -> dict:
    """PDF haqida ma'lumot beradi."""

    document = open_pdf(pdf_bytes)

    try:
        metadata = document.metadata or {}

        return {
            "page_count": document.page_count,
            "title": metadata.get("title") or "",
            "author": metadata.get("author") or "",
            "size_bytes": len(pdf_bytes),
        }

    finally:
        document.close()


def render_pdf_page(
    pdf_bytes: bytes,
    page_number: int,
    dpi: int = 200
) -> bytes:
    """
    PDF sahifasini PNG rasmga aylantiradi.
    Asl PDF fayl o'zgartirilmaydi.
    """

    if not isinstance(dpi, int) or dpi < 72 or dpi > 300:
        raise PDFProcessingError(
            "DPI qiymati 72 dan 300 gacha bo'lishi kerak."
        )

    document = open_pdf(pdf_bytes)

    try:
        if not isinstance(page_number, int):
            raise PDFProcessingError(
                "Sahifa raqami butun son bo'lishi kerak."
            )

        if page_number < 0 or page_number >= document.page_count:
            raise PDFProcessingError(
                "Sahifa raqami noto'g'ri."
            )

        page = document.load_page(page_number)

        scale = dpi / 72

        pixmap = page.get_pixmap(
            matrix=fitz.Matrix(scale, scale),
            colorspace=fitz.csRGB,
            alpha=False
        )

        return pixmap.tobytes("png")

    except PDFProcessingError:
        raise

    except Exception as error:
        raise PDFProcessingError(
            "PDF sahifasini rasmga aylantirib bo'lmadi."
        ) from error

    finally:
        document.close()


def create_pdf_from_images(
    pages: list[bytes],
    page_sizes: list[tuple[float, float]]
) -> bytes:
    """Sahifa rasmlaridan PDF yaratadi."""

    if not pages:
        raise PDFProcessingError(
            "PDF yaratish uchun sahifalar yo'q."
        )

    if len(pages) != len(page_sizes):
        raise PDFProcessingError(
            "Sahifalar soni va o'lchamlar soni mos emas."
        )

    output = fitz.open()

    try:
        for image_bytes, size in zip(pages, page_sizes):

            if not image_bytes:
                raise PDFProcessingError(
                    "Sahifa rasmi bo'sh."
                )

            try:
                width, height = size
                width = float(width)
                height = float(height)
            except (TypeError, ValueError):
                raise PDFProcessingError(
                    "Sahifa o'lchami noto'g'ri."
                )

            if width <= 0 or height <= 0:
                raise PDFProcessingError(
                    "Sahifa o'lchami noto'g'ri."
                )

            if width > 14400 or height > 14400:
                raise PDFProcessingError(
                    "Sahifa o'lchami ruxsat etilgan chegaradan katta."
                )

            page = output.new_page(
                width=width,
                height=height
            )

            page.insert_image(
                page.rect,
                stream=image_bytes,
                keep_proportion=False
            )

        return output.tobytes(
            garbage=3,
            deflate=True
        )

    except PDFProcessingError:
        raise

    except Exception as error:
        raise PDFProcessingError(
            "Yangi PDF yaratishda xatolik yuz berdi."
        ) from error

    finally:
        output.close()


def get_pdf_page_sizes(pdf_bytes: bytes) -> list:
    """PDF sahifalarining o'lchamlarini oladi."""

    document = open_pdf(pdf_bytes)

    try:
        return [
            (
                float(page.rect.width),
                float(page.rect.height)
            )
            for page in document
        ]

    finally:
        document.close()
