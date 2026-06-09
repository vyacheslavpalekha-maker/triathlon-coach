"""Text-to-speech via OpenAI."""

from pathlib import Path

from openai import AsyncOpenAI

from config import Settings


class TTSService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)

    async def synthesize(self, text: str, voice: str, output_path: Path) -> Path:
        speech_text = text[:4096]
        response = await self.client.audio.speech.create(
            model=self.settings.tts_model,
            voice=voice,
            input=speech_text,
        )
        output_path.parent.mkdir(parents=True, exist_ok=True)
        response.stream_to_file(str(output_path))
        return output_path
