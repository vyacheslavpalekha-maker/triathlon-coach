"""Speech-to-text via OpenAI Whisper."""

from pathlib import Path

from openai import AsyncOpenAI

from config import Settings


class STTService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)

    async def transcribe(self, audio_path: Path) -> str:
        with audio_path.open("rb") as audio_file:
            transcript = await self.client.audio.transcriptions.create(
                model=self.settings.whisper_model,
                file=audio_file,
                language="ru",
            )
        return transcript.text.strip()
