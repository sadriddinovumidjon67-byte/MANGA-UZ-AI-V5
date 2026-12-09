
import io
import logging
import textwrap
from dataclasses import dataclass

from PIL import (
    Image,
    ImageDraw,
    ImageFont,
    ImageOps,
    UnidentifiedImageError,
)

from config import MAX_IMAGE_SIZE_MB

logger = logging.getLogger(__name__)


class ImageProcessingError(Exception):
    pass


@dataclass
class ImageData:
    image_bytes: bytes
    mime_type: str
    width: int
    height: int


SUPPORTED_FORMATS = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}


def prepare_image(image_bytes: bytes) -> ImageData:
    if not image_bytes:
        raise ImageProcessingError("Rasm fayli bo'sh.")

    if len(image_bytes) > MAX_IMAGE_SIZE_MB * 1024 * 1024:
        raise ImageProcessingError(
            f"Rasm hajmi {MAX_IMAGE_SIZE_MB} MB dan katta."
        )

    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            image_format = image.format
            width, height = image.size

            if width <= 0 or height <= 0:
                raise ImageProcessingError("Rasm o'lchami noto'g'ri.")

            if width * height > 40_000_000:
                raise ImageProcessingError(
                    "Rasm o'lchami juda katta."
                )

            if image_format not in SUPPORTED_FORMATS:
                raise ImageProcessingError(
                    "Faqat JPEG, PNG va WEBP rasmlari qo'llab-quvvatlanadi."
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
            "Rasm buzilgan yoki formati noto'g'ri."
        ) from error

    return ImageData(
        image_bytes=image_bytes,
        mime_type=SUPPORTED_FORMATS[image_format],
        width=width,
        height=height,
    )


def _load_font(size: int, font_family: str = "WildWords"):
    """
    Avval loyihadagi shriftni qidiradi.
    Topilmasa Pillow standart shriftidan foydalanadi.
    """

    font_directory = (
        __import__("pathlib").Path(__file__).resolve().parent
        / "fonts"
    )

    candidates = {
        "WildWords": [
            "WildWords.ttf",
            "wildwords.ttf",
        ],
        "AnimeAce": [
            "AnimeAce.ttf",
            "animeace.ttf",
        ],
        "ComicNeue": [
            "ComicNeue.ttf",
            "comicneue.ttf",
        ],
    }

    for filename in candidates.get(
        font_family,
        candidates["WildWords"],
    ):
        path = font_directory / filename

        if path.exists():
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:
                logger.warning("Shrift ochilmadi: %s", path)

    try:
        return ImageFont.truetype("DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default()


def _wrap_text(
    text: str,
    font,
    draw: ImageDraw.ImageDraw,
    max_width: int,
) -> list[str]:
    words = text.split()

    if not words:
        return []

    lines = []
    current = ""

    for word in words:
        candidate = f"{current} {word}".strip()

        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)

            current = word

    if current:
        lines.append(current)

    return lines


def _fit_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    width: int,
    height: int,
    font_family: str,
):
    max_size = max(12, min(48, height // 3))
    min_size = 9

    for size in range(max_size, min_size - 1, -1):
        font = _load_font(size, font_family)

        lines = _wrap_text(
            text,
            font,
            draw,
            max(1, width - 12),
        )

        if not lines:
            return font, []

        line_height = max(
            font.getbbox("Ag")[3] - font.getbbox("Ag")[1],
            size,
        )

        total_height = line_height * len(lines)

        if (
            total_height <= height - 8
            and all(
                draw.textbbox((0, 0), line, font=font)[2]
                <= width - 12
                for line in lines
            )
        ):
            return font, lines

    font = _load_font(min_size, font_family)

    return font, _wrap_text(
        text,
        font,
        draw,
        max(1, width - 12),
    )


def render_translated_image(
    image_bytes: bytes,
    regions: list[dict],
    font_family: str = "WildWords",
) -> bytes:
    """
    Tarjima qilingan matnlarni rasm koordinatalariga
    joylashtiradi va PNG baytlarini qaytaradi.
    """

    prepare_image(image_bytes)

    try:
        with Image.open(io.BytesIO(image_bytes)) as original:
            image = ImageOps.exif_transpose(original).convert("RGB")

    except Exception as error:
        raise ImageProcessingError(
            "Rasmni qayta ochib bo'lmadi."
        ) from error

    width, height = image.size
    draw = ImageDraw.Draw(image)

    for region in regions:
        if not isinstance(region, dict):
            continue

        translation = region.get("translation", "")
        box = region.get("box")

        if not isinstance(translation, str) or not translation.strip():
            continue

        if (
            not isinstance(box, list)
            or len(box) != 4
            or any(
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                for value in box
            )
        ):
            continue

        x1, y1, x2, y2 = box

        if not (
            0 <= x1 < x2 <= 1000
            and 0 <= y1 < y2 <= 1000
        ):
            continue

        left = round(x1 * width / 1000)
        top = round(y1 * height / 1000)
        right = round(x2 * width / 1000)
        bottom = round(y2 * height / 1000)

        box_width = right - left
        box_height = bottom - top

        if box_width < 8 or box_height < 8:
            continue

        kind = region.get("kind", "other")

        # Nutq pufakchalari va izohlar uchun fon.
        # Murakkab fonli joylarda asl tasvirning bir qismi
        # yopilishi mumkin.
        if kind in {"bubble", "thought", "narration"}:
            fill = (255, 255, 255)
            text_color = (20, 20, 20)
        else:
            fill = (245, 245, 245)
            text_color = (20, 20, 20)

        draw.rounded_rectangle(
            (left, top, right, bottom),
            radius=max(2, min(10, box_height // 8)),
            fill=fill,
        )

        font, lines = _fit_text(
            draw,
            translation.strip(),
            box_width,
            box_height,
            font_family,
        )

        if not lines:
            continue

        bbox = draw.textbbox((0, 0), "Ag", font=font)
        line_height = max(
            bbox[3] - bbox[1] + 3,
            10,
        )

        total_height = line_height * len(lines)
        current_y = top + max(
            2,
            (box_height - total_height) // 2,
        )

        for line in lines:
            line_box = draw.textbbox(
                (0, 0),
                line,
                font=font,
            )

            line_width = line_box[2] - line_box[0]

            current_x = left + max(
                3,
                (box_width - line_width) // 2,
            )

            draw.text(
                (current_x, current_y),
                line,
                font=font,
                fill=text_color,
            )

            current_y += line_height

    output = io.BytesIO()

    image.save(
        output,
        format="PNG",
        optimize=True,
    )

    return output.getvalue()


def get_image_info(image_bytes: bytes) -> dict:
    data = prepare_image(image_bytes)

    return {
        "mime_type": data.mime_type,
        "width": data.width,
        "height": data.height,
        "size_bytes": len(image_bytes),
    }
