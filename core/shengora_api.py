import httpx

from config import (
    SHENGORA_BASE_URL,
    SHENGORA_API_KEY,
)


class ShengoraAPIError(Exception):
    """Shengora API bilan bog'liq xatolar."""
    pass


class ShengoraAPI:

    def __init__(self):
        self.base_url = SHENGORA_BASE_URL.rstrip("/")
        self.api_key = SHENGORA_API_KEY

        if not self.base_url:
            raise ShengoraAPIError(
                "SHENGORA_BASE_URL sozlanmagan."
            )

        if not self.api_key:
            raise ShengoraAPIError(
                "SHENGORA_API_KEY sozlanmagan."
            )

        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    async def request(
        self,
        method: str,
        endpoint: str,
        json_data: dict | None = None,
    ):

        if not endpoint.startswith("/v1/"):
            raise ShengoraAPIError(
                "API endpoint noto'g'ri."
            )

        url = f"{self.base_url}{endpoint}"

        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(180.0),
                follow_redirects=False,
            ) as client:

                response = await client.request(
                    method=method,
                    url=url,
                    headers=self.headers,
                    json=json_data,
                )

                response.raise_for_status()

                try:
                    data = response.json()
                except ValueError as error:
                    raise ShengoraAPIError(
                        "API JSON formatida javob bermadi."
                    ) from error

                if not isinstance(data, dict):
                    raise ShengoraAPIError(
                        "API javob formati noto'g'ri."
                    )

                return data

        except httpx.HTTPStatusError as error:
            status = error.response.status_code

            raise ShengoraAPIError(
                f"Shengora API HTTP xatosi: {status}"
            ) from error

        except httpx.TimeoutException as error:
            raise ShengoraAPIError(
                "Shengora API javob berish uchun ko'p vaqt sarfladi."
            ) from error

        except httpx.RequestError as error:
            raise ShengoraAPIError(
                "Shengora API bilan bog'lanib bo'lmadi."
            ) from error

    async def health(self):
        return await self.request(
            "GET",
            "/v1/health",
        )

    async def account_info(self):
        return await self.request(
            "GET",
            "/v1/me",
        )

    async def translate(
        self,
        image_base64: str,
        target_lang: str = "uz",
        mime_type: str = "image/jpeg",
        font_family: str = "default",
        return_regions: bool = True,
    ):

        if not image_base64:
            raise ShengoraAPIError(
                "Tarjima uchun rasm berilmagan."
            )

        payload = {
            "image_base64": image_base64,
            "target_lang": target_lang,
            "mime_type": mime_type,
            "font_family": font_family,
            "return_regions": return_regions,
        }

        return await self.request(
            "POST",
            "/v1/translate",
            json_data=payload,
        )
