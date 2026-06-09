"""Intent detection tests."""

from utils.intent import (
    parse_mode_from_text,
    parse_voice_name,
    should_use_rag,
    wants_exercise_images,
    wants_photo_analysis,
    wants_voice_response,
)


def test_parse_mode_typo():
    assert parse_mode_from_text("/Mode/rag") == "rag"
    assert parse_mode_from_text("/mode:voice") == "voice"


def test_parse_voice_name():
    assert parse_voice_name("Ash") == "ash"
    assert parse_voice_name("hello") is None


def test_wants_voice_response():
    assert wants_voice_response("Ответь голосовым сообщением")
    assert not wants_voice_response("Какой пульс на тренировке?")


def test_wants_photo_analysis():
    assert wants_photo_analysis("можешь проанализировать технику бега по фотографии?")
    assert not wants_photo_analysis("Какой пульс на тренировке?")


def test_wants_photo_analysis_not_triggered_by_exercise_request():
    text = "подготовь фото специальных беговых упражнений с комментариями"
    assert wants_exercise_images(text)
    assert not wants_photo_analysis(text)


def test_wants_exercise_images():
    assert wants_exercise_images("подготовь фото специальных беговых упражнений с комментариями")
    assert wants_exercise_images("покажи картинки беговых упражнений")
    assert not wants_exercise_images("Как правильно бегать?")


def test_should_use_rag_skips_photo_questions():
    assert not should_use_rag("проанализируй технику бега по фото", "text")


def test_should_use_rag():
    assert should_use_rag("Подготовь тренировочный план", "text")
    assert should_use_rag("Привет", "rag")
    assert not should_use_rag("Привет", "text")
