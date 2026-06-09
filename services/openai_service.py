"""OpenAI chat and vision service."""

import base64
from typing import Any

from openai import AsyncOpenAI

from config import TRIATHLON_COACH_SYSTEM_PROMPT, Settings


class OpenAIService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)

    async def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        extra_system: str | None = None,
    ) -> str:
        system_content = TRIATHLON_COACH_SYSTEM_PROMPT
        if extra_system:
            system_content = f"{system_content}\n\n{extra_system}"

        full_messages: list[dict[str, Any]] = [
            {"role": "system", "content": system_content},
            *messages,
        ]

        response = await self.client.chat.completions.create(
            model=self.settings.openai_model,
            messages=full_messages,
            temperature=0.7,
            max_tokens=2000,
        )
        return response.choices[0].message.content or ""

    async def analyze_image_bytes(
        self,
        image_bytes: bytes,
        mime_type: str,
        user_prompt: str,
        history: list[dict[str, Any]] | None = None,
    ) -> str:
        b64 = base64.standard_b64encode(image_bytes).decode("ascii")
        data_url = f"data:{mime_type};base64,{b64}"

        vision_prompt = (
            "Пользователь отправил фото, связанное с триатлоном (техника, экипировка, тренировка). "
            "Внимательно изучи изображение и проанализируй как тренер: техника, ошибки, рекомендации."
        )
        if user_prompt.strip():
            vision_prompt = f"{vision_prompt}\n\nВопрос пользователя: {user_prompt}"

        content: list[dict[str, Any]] = [
            {"type": "text", "text": vision_prompt},
            {"type": "image_url", "image_url": {"url": data_url, "detail": "high"}},
        ]

        messages: list[dict[str, Any]] = [
            {"role": "system", "content": TRIATHLON_COACH_SYSTEM_PROMPT},
        ]
        if history:
            messages.extend(history[-6:])
        messages.append({"role": "user", "content": content})

        response = await self.client.chat.completions.create(
            model=self.settings.openai_model,
            messages=messages,
            temperature=0.5,
            max_tokens=2000,
        )
        return response.choices[0].message.content or ""
