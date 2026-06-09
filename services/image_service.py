"""Image generation via OpenAI."""

import base64
import logging
from dataclasses import dataclass

import httpx
from openai import AsyncOpenAI, BadRequestError

from config import Settings

logger = logging.getLogger("triathlon_coach.images")

RUNNING_DRILLS = (
    {
        "title": "A-skip (бег с подъёмом колена)",
        "prompt": (
            "Instructional side-view illustration of an athlete performing A-skip running drill: "
            "high knee lift, opposite arm swing, mid-air skip on athletics track. "
            "Clean coaching diagram style, simple background, no text, no watermark."
        ),
        "caption": (
            "🏃 <b>A-skip</b>\n"
            "Поднимайте колено до 90°, активно работайте руками в противофазе. "
            "30–50 м, 2–3 подхода перед беговой тренировкой."
        ),
    },
    {
        "title": "B-skip (бег с проносом голени)",
        "prompt": (
            "Instructional side-view illustration of an athlete performing B-skip running drill: "
            "high knee then extending lower leg forward before foot strike. Athletics track. "
            "Clean coaching diagram style, simple background, no text, no watermark."
        ),
        "caption": (
            "🏃 <b>B-skip</b>\n"
            "После подъёма колена «проведите» голень вперёд и мягко поставьте стопу. "
            "Развивает координацию и технику постановки стопы."
        ),
    },
    {
        "title": "High knees (бег с высоким подниманием колен)",
        "prompt": (
            "Instructional front-side view of an athlete running in place with high knees, "
            "knees at hip height, quick cadence, athletic wear. "
            "Clean coaching diagram style, simple background, no text, no watermark."
        ),
        "caption": (
            "🏃 <b>High knees</b>\n"
            "Быстрый каденс, колени на уровне бёдер, корпус прямой. "
            "20–30 сек × 3–4, отличная разминка перед интервалами."
        ),
    },
    {
        "title": "Butt kicks (бег с захватом пятками ягодиц)",
        "prompt": (
            "Instructional side-view illustration of an athlete performing butt kicks running drill: "
            "heels kicking toward glutes while moving forward on track. "
            "Clean coaching diagram style, simple background, no text, no watermark."
        ),
        "caption": (
            "🏃 <b>Butt kicks</b>\n"
            "Пятки к ягодицам, колени направлены вниз, короткий быстрый шаг. "
            "30–50 м для активации задней поверхности бедра и разминки."
        ),
    },
)


@dataclass(frozen=True)
class GeneratedImage:
    image_bytes: bytes
    caption: str


@dataclass
class DrillGenerationResult:
    images: list[GeneratedImage]
    errors: list[str]


class ImageGenerationService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)

    def _build_params(self, prompt: str) -> dict:
        model = self.settings.image_model
        params: dict = {"model": model, "prompt": prompt, "n": 1}

        if model.startswith("dall-e-3"):
            params["size"] = "1024x1024"
            params["quality"] = "standard"
        elif model.startswith("dall-e-2"):
            params["size"] = "1024x1024"
        else:
            params["size"] = "1024x1024"
        return params

    async def _download_url(self, url: str) -> bytes:
        async with httpx.AsyncClient(follow_redirects=True, timeout=120.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.content

    async def _extract_bytes(self, response) -> bytes:
        item = response.data[0]
        if getattr(item, "b64_json", None):
            return base64.b64decode(item.b64_json)
        if item.url:
            return await self._download_url(item.url)
        raise RuntimeError("API не вернул URL или base64 изображения")

    async def generate_image(self, prompt: str) -> bytes:
        params = self._build_params(prompt)
        try:
            response = await self.client.images.generate(**params)
            return await self._extract_bytes(response)
        except BadRequestError as exc:
            if "quality" in str(exc).lower():
                params.pop("quality", None)
                response = await self.client.images.generate(**params)
                return await self._extract_bytes(response)
            raise

    async def generate_running_drills(self, limit: int = 4) -> DrillGenerationResult:
        images: list[GeneratedImage] = []
        errors: list[str] = []
        for drill in RUNNING_DRILLS[:limit]:
            try:
                image_bytes = await self.generate_image(drill["prompt"])
                images.append(GeneratedImage(image_bytes=image_bytes, caption=drill["caption"]))
            except Exception as exc:
                msg = f"{drill['title']}: {exc}"
                logger.exception("Failed to generate image for %s", drill["title"])
                errors.append(msg)
        return DrillGenerationResult(images=images, errors=errors)
