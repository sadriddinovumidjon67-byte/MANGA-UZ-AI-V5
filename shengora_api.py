import httpx

from config import SHENGORA_BASE_URL, SHENGORA_API_KEY


class ShengoraAPIError(Exception):
    pass


class ShengoraAPI:

    def __init__(self):
        self.base_url = SHENGORA_BASE_URL.rstrip("/")
        self.api_key = SHENGORA_API_KEY

        if not self.base_url:
            raise ShengoraAPIError("SHENGORA_BASE_URL sozlanmagan.")

        if not self.api_key:
            raise ShengoraAPIError("SHENGORA_API_KEY sozlanmagan.")

        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def request(self, method, endpoint, json_data=None):
        if not endpoint.startswith("/v1/"):
            raise ShengoraAPIError("API endpoint noto'g'ri.")

        try:
            async with httpx.AsyncClient(
                timeout=180.0,
                follow_redirects=False,
            ) as client:

                response = await client.request(
                    method=method,
                    url=f"{self.base_url}{endpoint}",
                    headers=self.headers,
                    json=json_data,
                )

                response.raise_for_status()
                data = response.json()

                if not isinstance(data, dict):
                    raise ShengoraAPIError("API javob formati noto'g'ri.")

                return data

        except httpx.HTTPStatusError as error:
            raise ShengoraAPIError(
                f"HTTP xatosi: {error.response.status_code}"
            ) from error

        except httpx.TimeoutException as error:
            raise ShengoraAPIError("API javob berish vaqti tugadi.") from error

        except httpx.RequestError as error:
            raise ShengoraAPIError("API bilan bog'lanib bo'lmadi.") from error

        except ValueError as error:
            raise ShengoraAPIError("API JSON formatida javob bermadi.") from error

    async def health(self):
        return await self.request("GET", "/v1/health")

    async def account_info(self):
        return await self.request("GET", "/v1/me")

    async def translate(
        self,
        image_base64: str,
        target_lang: str = "uz",
        font_family: str = "WildWords",
        mime_type: str = "image/jpeg",
        return_regions: bool = True,
    ):
        if not image_base64:
            raise ShengoraAPIError("Rasm Base64 ma'lumoti bo'sh.")

        if mime_type not in ("image/jpeg", "image/png"):
            raise ShengoraAPIError("Faqat JPEG va PNG rasmlar qo'llab-quvvatlanadi.")

        payload = {
            "image_base64": image_base64,
            "target_lang": target_lang,
            "font_family": font_family,
            "mime_type": mime_type,
            "return_regions": return_regions,
        }

        return await self.request(
            "POST",
            "/v1/translate",
            json_data=payload,
        )
