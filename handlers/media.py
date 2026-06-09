"""Photo and image handlers."""

import io

from aiogram import F, Router
from aiogram.enums import ChatAction
from aiogram.types import Message

router = Router()


def register_media(router_instance: Router, deps: dict) -> None:
    openai_service = deps["openai_service"]
    tts_service = deps["tts_service"]
    session_manager = deps["session_manager"]
    settings = deps["settings"]

    @router_instance.message(F.photo)
    async def handle_photo(message: Message) -> None:
        session = session_manager.get(message.from_user.id)
        mode = session.mode or settings.bot_mode
        voice_mode = mode == "voice"
        voice_name = session.voice or settings.default_voice

        await message.bot.send_chat_action(message.chat.id, ChatAction.TYPING)

        photo = message.photo[-1]
        tg_file = await message.bot.get_file(photo.file_id)

        buffer = io.BytesIO()
        await message.bot.download_file(tg_file.file_path, buffer)
        image_bytes = buffer.getvalue()
        mime_type = "image/jpeg"
        session.set_last_image(image_bytes, mime_type)

        caption = message.caption or "Проанализируй технику и дай рекомендации."
        history = session.get_messages(settings.max_history_messages)

        try:
            reply = await openai_service.analyze_image_bytes(
                image_bytes, mime_type, caption, history
            )
        except Exception as exc:
            await message.answer(f"❌ Ошибка анализа изображения: {exc}")
            return

        session.add_message("user", f"[Фото] {caption}")
        session.add_message("assistant", reply)

        from handlers.messages import _send_response

        await _send_response(
            message,
            message.bot,
            reply,
            voice_mode=voice_mode,
            voice_name=voice_name,
            tts_service=tts_service,
        )
