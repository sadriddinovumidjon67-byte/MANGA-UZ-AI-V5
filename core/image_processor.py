import base64
import io
from dataclasses import dataclass

from PIL import Image, UnidentifiedImageError

from config import MAX_IMAGE_SIZE_MB


@dataclass
class ImageData:
    image_bytes: bytes
    mime_type: str
    width: int
    height: int
    base64_data: str


class ImageProcessingError(Exception):
    pass


SUPPORTED_FORMATS = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
    "GIF": "image/gif",
    "BMP": "image/bmp",
}


def prepare_image(image_bytes: bytes) -> ImageData:
    """
    Rasmni tekshiradi va API uchun tayyorlaydi.
    Asl baytlar va o'lchamlar o'zgartirilmaydi.
    """

    if not image_bytes:
        raise ImageProcessingError("Rasm fayli bo'sh.")

    max_size = MAX_IMAGE_SIZE_MB * 1024 * 1024

    if len(image_bytes) > max_size:
        raise ImageProcessingError(
            f"Rasm hajmi {MAX_IMAGE_SIZE_MB} MB dan katta."
        )

    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            image_format = image.format
            width, height = image.size

            if width <= 0 or height <= 0:
                raise ImageProcessingError(
                    "Rasm o'lchami noto'g'ri."
                )

            if width * height > 100_000_000:
                raise ImageProcessingError(
                    "Rasm o'lchami juda katta."
                )

            image.verify()

    except ImageProcessingError:
        raise

    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
    ) as error:
        raise ImageProcessingError(
            "Rasm formati noto'g'ri yoki fayl buzilgan."
        ) from error

    mime_type = SUPPORTED_FORMATS.get(image_format)

    if not mime_type:
        raise ImageProcessingError(
            f"Bu rasm formati qo'llab-quvvatlanmaydi: {image_format}"
        )

    encoded = base64.b64encode(
        image_bytes
    ).decode("ascii")

    return ImageData(
        image_bytes=image_bytes,
        mime_type=mime_type,
        width=width,
        height=height,
        base64_data=encoded,
    )


def decode_base64_image(encoded: str) -> bytes:
    """
    Base64 ma'lumotni haqiqiy rasm baytlariga qaytaradi.
    """

    if not encoded:
        raise ImageProcessingError(
            "Base64 ma'lumot bo'sh."
        )

    try:
        image_bytes = base64.b64decode(
            encoded,
            validate=True,
        )

        if not image_bytes:
            raise ImageProcessingError(
                "Qaytarilgan rasm bo'sh."
            )

        prepare_image(image_bytes)

        return image_bytes

    except ImageProcessingError:
        raise

    except (ValueError, TypeError) as error:
        raise ImageProcessingError(
            "Base64 rasm ma'lumoti noto'g'ri."
        ) from error


def get_image_info(image_bytes: bytes) -> dict:
    """
    Rasm haqida asosiy ma'lumotlarni qaytaradi.
    """

    data = prepare_image(image_bytes)

    return {
        "mime_type": data.mime_type,
        "width": data.width,
        "height": data.height,
        "size_bytes": len(data.image_bytes),
    }
