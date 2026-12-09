import logging
from typing import Any

import httpx

from config import (
    AI1_API_KEY,
    AI1_MODEL,
    AI2_API_KEY,
    AI2_MODEL,
    AI1_BASE_URL,
    AI2_BASE_URL,
)

logger = logging.getLogger(__name__)


class AITranslationError(Exception):
    pass


class AIProvider:
    def __init__(
        self,
        name: str,
        api_key: str,
        model: str,
        base_url: str = "",
    ):
        self.name = name
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    @property
    def available(self) -> bool:
        return bool(
            self.api_key
            and self.model
            and self.base_url
        )

    async def translate_text(self, text: str) -> str:
        if not self.available:
            raise AITranslationError(
                f"{self.name} sozlanmagan."
            )

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a professional manga translator. "
                        "Translate the given text accurately into Uzbek. "
                        "Preserve meaning, names and dialogue tone. "
                        "Return only the translated text."
                    ),
                },
                {
                    "role": "user",
                    "content": text,
                },
            ],
            "temperature": 0.2,
        }

        try:
            async with httpx.AsyncClient(
                timeout=90.0
            ) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )

                response.raise_for_status()
                data = response.json()

            choices = data.get("choices", [])

            if not choices:
                raise AITranslationError(
                    f"{self.name} noto'g'ri javob qaytardi."
                )

            result = (
                choices[0]
                .get("message", {})
                .get("content", "")
            )

            if not isinstance(result, str) or not result.strip():
                raise AITranslationError(
                    f"{self.name} bo'sh javob qaytardi."
                )

            return result.strip()

        except httpx.HTTPError as error:
            raise AITranslationError(
                f"{self.name} API xatosi: {error}"
            ) from error

        except (ValueError, KeyError, IndexError, TypeError) as error:
            raise AITranslationError(
                f"{self.name} javobini o'qib bo'lmadi."
            ) from error


AI1 = AIProvider(
    name="AI 1",
    api_key=AI1_API_KEY,
    model=AI1_MODEL,
    base_url=AI1_BASE_URL,
)

AI2 = AIProvider(
    name="AI 2",
    api_key=AI2_API_KEY,
    model=AI2_MODEL,
    base_url=AI2_BASE_URL,
)


async def translate_with_fallback(
    text: str,
) -> dict[str, Any]:

    if not text or not text.strip():
        raise AITranslationError(
            "Tarjima uchun matn berilmagan."
        )

    errors = []

    for provider in (AI1, AI2):
        if not provider.available:
            errors.append(
                f"{provider.name}: sozlanmagan"
            )
            continue

        try:
            translated = await provider.translate_text(text)

            return {
                "success": True,
                "provider": provider.name,
                "translated_text": translated,
            }

        except AITranslationError as error:
            logger.warning(
                "%s ishlamadi: %s",
                provider.name,
                error,
            )
            errors.append(str(error))

    raise AITranslationError(
        "Barcha AI provayderlar ishlamadi. "
        + " | ".join(errors)
    )
