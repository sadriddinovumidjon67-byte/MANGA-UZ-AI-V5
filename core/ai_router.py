
import asyncio
import base64
import json
import logging
import re
from typing import Any

import httpx

from config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    AI_TIMEOUT,
)

logger = logging.getLogger(__name__)


class AITranslationError(Exception):
    pass


SYSTEM_PROMPT = """
You are an expert manga and manhwa translator.

Analyze the provided comic page and detect every readable text region.

Translate all detected text into Uzbek.

Rules:
1. Preserve the original meaning and character personality.
2. Keep character names unchanged unless a recognized Uzbek form exists.
3. Preserve dialogue tone, emotion and context.
4. Detect speech bubbles, narration, thoughts and sound effects.
5. Do not invent missing or unreadable text.
6. Return valid JSON only.
7. Coordinates must be normalized from 0 to 1000.
8. x1 and y1 are the top-left corner.
9. x2 and y2 are the bottom-right corner.
10. Each region must contain its own translated text.

Required JSON format:

{
  "texts": [
    {
      "original": "Original text",
      "translation": "O'zbekcha tarjima",
      "box": [100, 100, 500, 300],
      "kind": "bubble"
    }
  ]
}

Allowed kinds:
bubble, narration, thought, sound_effect, sign, other.

If no readable text exists, return:
{"texts":[]}
"""


def _extract_json(raw: str) -> dict[str, Any]:
    raw = raw.strip()

    raw = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        raw,
        flags=re.IGNORECASE,
    ).strip()

    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)

        if not match:
            raise AITranslationError(
                "AI javobidan JSON topilmadi."
            )

        try:
            result = json.loads(match.group(0))
        except json.JSONDecodeError as error:
            raise AITranslationError(
                "AI noto'g'ri JSON qaytardi."
            ) from error

    if not isinstance(result, dict):
        raise AITranslationError("AI javob formati noto'g'ri.")

    return result


def _validate_result(data: dict[str, Any]) -> dict[str, Any]:
    regions = data.get("texts")

    if not isinstance(regions, list):
        raise AITranslationError(
            "AI matnlar ro'yxatini qaytarmadi."
        )

    validated = []

    for item in regions:
        if not isinstance(item, dict):
            continue

        original = item.get("original")
        translation = item.get("translation")
        box = item.get("box")
        kind = item.get("kind", "other")

        if not isinstance(original, str) or not original.strip():
            continue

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

        allowed_kinds = {
            "bubble",
            "narration",
            "thought",
            "sound_effect",
            "sign",
            "other",
        }

        if kind not in allowed_kinds:
            kind = "other"

        validated.append({
            "original": original.strip(),
            "translation": translation.strip(),
            "box": [
                round(x1),
                round(y1),
                round(x2),
                round(y2),
            ],
            "kind": kind,
        })

    return {
        "texts": validated
    }


async def _gemini_request(
    image_bytes: bytes,
    mime_type: str,
) -> str:
    if not GEMINI_API_KEY:
        raise AITranslationError("Gemini API kaliti sozlanmagan.")

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent"
    )

    payload = {
        "systemInstruction": {
            "parts": [{"text": SYSTEM_PROMPT}]
        },
        "contents": [{
            "parts": [
                {"text": "Translate this manga page into Uzbek."},
                {
                    "inline_data": {
                        "mime_type": mime_type,
                        "data": base64.b64encode(
                            image_bytes
                        ).decode("ascii"),
                    }
                },
            ]
        }],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json",
        },
    }

    async with httpx.AsyncClient(
        timeout=AI_TIMEOUT
    ) as client:
        response = await client.post(
            url,
            headers={
                "x-goog-api-key": GEMINI_API_KEY,
                "Content-Type": "application/json",
            },
            json=payload,
        )

        response.raise_for_status()
        data = response.json()

    candidates = data.get("candidates", [])

    if not candidates:
        raise AITranslationError(
            "Gemini tarjima natijasini qaytarmadi."
        )

    parts = (
        candidates[0]
        .get("content", {})
        .get("parts", [])
    )

    result = "".join(
        part.get("text", "")
        for part in parts
        if isinstance(part, dict)
    )

    if not result.strip():
        raise AITranslationError("Gemini bo'sh javob qaytardi.")

    return result


async def _openai_request(
    image_bytes: bytes,
    mime_type: str,
) -> str:
    if not OPENAI_API_KEY:
        raise AITranslationError("OpenAI API kaliti sozlanmagan.")

    encoded = base64.b64encode(
        image_bytes
    ).decode("ascii")

    payload = {
        "model": OPENAI_MODEL,
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Translate this manga page into Uzbek.",
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": (
                                f"data:{mime_type};base64,{encoded}"
                            ),
                            "detail": "high",
                        },
                    },
                ],
            },
        ],
        "temperature": 0.1,
        "response_format": {
            "type": "json_object"
        },
    }

    async with httpx.AsyncClient(
        timeout=AI_TIMEOUT
    ) as client:
        response = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENAI_API_KEY}",
                "Content-Type": "application/json",
            },
            json=payload,
        )

        response.raise_for_status()
        data = response.json()

    choices = data.get("choices", [])

    if not choices:
        raise AITranslationError(
            "OpenAI tarjima natijasini qaytarmadi."
        )

    result = choices[0].get("message", {}).get("content", "")

    if not isinstance(result, str) or not result.strip():
        raise AITranslationError("OpenAI bo'sh javob qaytardi.")

    return result


async def translate_image(
    image_bytes: bytes,
    mime_type: str,
) -> dict[str, Any]:
    """
    Manga/manhwa sahifasidagi matnlarni aniqlaydi,
    o'zbekchaga tarjima qiladi va koordinatalarni qaytaradi.
    """

    if not image_bytes:
        raise AITranslationError("Rasm bo'sh.")

    if mime_type not in {
        "image/jpeg",
        "image/png",
        "image/webp",
    }:
        raise AITranslationError(
            "AI uchun qo'llab-quvvatlanmaydigan rasm formati."
        )

    errors = []

    providers = [
        ("Gemini", _gemini_request),
        ("OpenAI", _openai_request),
    ]

    for provider_name, request_function in providers:
        if provider_name == "Gemini" and not GEMINI_API_KEY:
            continue

        if provider_name == "OpenAI" and not OPENAI_API_KEY:
            continue

        try:
            raw = await request_function(
                image_bytes,
                mime_type,
            )

            parsed = _extract_json(raw)
            validated = _validate_result(parsed)

            if not validated["texts"]:
                logger.warning(
                    "%s hech qanday matn aniqlamadi.",
                    provider_name,
                )

            return {
                "success": True,
                "provider": provider_name,
                "texts": validated["texts"],
                "count": len(validated["texts"]),
            }

        except asyncio.CancelledError:
            raise

        except Exception as error:
            logger.warning(
                "%s tarjima xatosi: %s",
                provider_name,
                error,
            )
            errors.append(
                f"{provider_name}: {type(error).__name__}"
            )

    raise AITranslationError(
        "Tarjima bajarilmadi. " + " | ".join(errors)
    )
