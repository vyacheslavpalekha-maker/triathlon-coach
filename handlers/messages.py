"""Text and voice message handlers."""

import tempfile
from pathlib import Path

from aiogram import Bot, F, Router
from aiogram.enums import ChatAction
from aiogram.types import BufferedInputFile, FSInputFile, Message

from utils.intent import (
    parse_voice_name,
    should_use_rag,
    wants_exercise_images,
    wants_photo_analysis,
    wants_voice_response,
)

router = Router()


async def _send_response(
    message: Message,
    bot: Bot,
    text: str,
    *,
    voice_mode: bool,
    voice_name: str,
    tts_service,
) -> None:
    if voice_mode and tts_service:
        await message.answer(text[:4096])
        try:
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
                tmp_path = Path(tmp.name)
            await tts_service.synthesize(text, voice_name, tmp_path)
            await message.answer_voice(FSInputFile(tmp_path))
            tmp_path.unlink(missing_ok=True)
        except Exception:
            await message.answer("⚠️ Не удалось синтезировать голос. Ответ отправлен текстом.")
    else:
        chunk_size = 4000
        for i in range(0, len(text), chunk_size):
            await message.answer(text[i : i + chunk_size])


def register_messages(router_instance: Router, deps: dict) -> None:
    openai_service = deps["openai_service"]
    stt_service = deps["stt_service"]
    tts_service = deps["tts_service"]
    image_service = deps["image_service"]
    rag_retriever = deps["rag_retriever"]
    session_manager = deps["session_manager"]
    settings = deps["settings"]

    async def process_user_text(message: Message, user_text: str) -> None:
        if not user_text.strip():
            await message.answer("Не удалось распознать сообщение. Попробуйте ещё раз.")
            return

        voice_name_choice = parse_voice_name(user_text)
        if voice_name_choice:
            session = session_manager.get(message.from_user.id)
            session.voice = voice_name_choice
            await message.answer(
                f"✅ Голос изменён: <b>{voice_name_choice}</b>\n"
                f"Используйте /mode voice или напишите «ответь голосом» для голосовых ответов."
            )
            return

        session = session_manager.get(message.from_user.id)
        mode = session.mode or settings.bot_mode
        voice_mode = mode == "voice" or wants_voice_response(user_text)
        voice_name = session.voice or settings.default_voice

        await message.bot.send_chat_action(message.chat.id, ChatAction.TYPING)

        if wants_exercise_images(user_text):
            await message.answer(
                "🎨 Генерирую иллюстрации беговых упражнений (ABC-drills). "
                "Это займёт 1–2 минуты…"
            )
            await message.bot.send_chat_action(message.chat.id, ChatAction.UPLOAD_PHOTO)
            try:
                result = await image_service.generate_running_drills()
            except Exception as exc:
                await message.answer(f"❌ Не удалось сгенерировать изображения: {exc}")
                return
            if not result.images:
                detail = result.errors[0] if result.errors else "неизвестная ошибка"
                await message.answer(
                    "❌ Не удалось создать изображения.\n\n"
                    f"Причина: {detail}\n\n"
                    "Проверьте доступ к Image API в OpenAI и параметр IMAGE_MODEL "
                    "(dall-e-3 или gpt-image-1) в .env"
                )
                return
            for item in result.images:
                photo = BufferedInputFile(item.image_bytes, filename="drill.jpg")
                await message.answer_photo(photo, caption=item.caption)
            if result.errors:
                await message.answer(
                    f"⚠️ Часть изображений не создана ({len(result.errors)} из 4)."
                )
            summary = (
                "✅ <b>Специальные беговые упражнения (ABC)</b>\n\n"
                "Выполняйте их 2–3 раза в неделю перед основной беговой работой: "
                "20–50 м каждое, 2–3 подхода, лёгкий темп.\n"
                "Источник техники: Technique_Tips.txt"
            )
            session.add_message("user", user_text)
            session.add_message("assistant", summary)
            await message.answer(summary)
            return

        if wants_photo_analysis(user_text):
            if session.last_image_bytes:
                history = session.get_messages(settings.max_history_messages)
                try:
                    reply = await openai_service.analyze_image_bytes(
                        session.last_image_bytes,
                        session.last_image_mime,
                        user_text,
                        history,
                    )
                except Exception as exc:
                    await message.answer(f"❌ Ошибка анализа изображения: {exc}")
                    return
                session.add_message("user", user_text)
                session.add_message("assistant", reply)
                await _send_response(
                    message,
                    message.bot,
                    reply,
                    voice_mode=voice_mode,
                    voice_name=voice_name,
                    tts_service=tts_service,
                )
                return
            await message.answer(
                "📸 Отправьте фото техники (бег, плавание, велосипед), "
                "и я разберу её. Можно добавить подпись с вопросом."
            )
            return

        extra_system = None
        sources_note = ""

        if should_use_rag(user_text, mode):
            context, sources = await rag_retriever.get_context(user_text)
            if context:
                extra_system = (
                    "Используй следующую информацию из базы знаний для ответа. "
                    "При составлении планов — бери конкретные недели, дни и упражнения из контекста. "
                    "Если информации недостаточно — дополни, но явно укажи это.\n\n"
                    f"{context}"
                )
                if sources:
                    sources_note = f"\n\n📚 Источники: {', '.join(sources)}"
            elif mode == "rag":
                extra_system = (
                    "База знаний пуста или не найдено релевантных фрагментов. "
                    "Ответь на основе своих знаний как тренер по триатлону."
                )

        session.add_message("user", user_text)
        history = session.get_messages(settings.max_history_messages)

        try:
            reply = await openai_service.chat(history, extra_system=extra_system)
        except Exception as exc:
            await message.answer(f"❌ Ошибка при обращении к AI: {exc}")
            session.history.pop()
            return

        session.add_message("assistant", reply)
        full_reply = reply + sources_note
        await _send_response(
            message,
            message.bot,
            full_reply,
            voice_mode=voice_mode,
            voice_name=voice_name,
            tts_service=tts_service,
        )

    @router_instance.message(F.text & ~F.text.startswith("/"))
    async def handle_text(message: Message) -> None:
        await process_user_text(message, message.text or "")

    @router_instance.message(F.voice)
    async def handle_voice(message: Message) -> None:
        await message.bot.send_chat_action(message.chat.id, ChatAction.TYPING)
        file = await message.bot.get_file(message.voice.file_id)
        with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        await message.bot.download_file(file.file_path, tmp_path)
        try:
            user_text = await stt_service.transcribe(tmp_path)
        except Exception as exc:
            await message.answer(f"❌ Ошибка распознавания голоса: {exc}")
            return
        finally:
            tmp_path.unlink(missing_ok=True)

        await message.answer(f"🎤 <i>Вы сказали:</i> {user_text}")
        await process_user_text(message, user_text)
