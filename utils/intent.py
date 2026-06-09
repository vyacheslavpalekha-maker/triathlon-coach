"""User intent helpers."""

import re

from config import VALID_MODES, VALID_VOICES

RAG_KEYWORDS = re.compile(
    r"тренировочн|тренировк|план|программ|питани|калори|гидрат|"
    r"техник|крол|плав|бег|велос|вело|"
    r"восстанов|травм|растяж|болит|"
    r"стратег|гонк|дистанц|олимпий|спринт|ironman|айрон|70\.3|"
    r"пульс|зон[аы]|интенсив",
    re.IGNORECASE,
)

VOICE_REQUEST = re.compile(
    r"голосов(?:ым|ое|ом)?\s*(?:сообщени|ответ)|"
    r"ответь\s+голосом|скажи\s+голосом|"
    r"отправь\s+голос|озвуч",
    re.IGNORECASE,
)

PHOTO_ANALYSIS_REQUEST = re.compile(
    r"(?:проанализир\w*|разбер\w*|оцен\w*|провер\w*|посмотри\s+на|что\s+не\s+так\s+с)"
    r".*(?:фото|фотограф\w*|снимок|изображени\w*)|"
    r"(?:фото|фотограф\w*|снимок|изображени\w*).*(?:проанализир\w*|разбер\w*|оцен\w*|провер\w*)|"
    r"по\s+(?:этому\s+|этой\s+|отправленн\w+\s+)?(?:фото|снимку|изображению)|"
    r"на\s+(?:фото|снимке|изображении)|"
    r"(?:мо[ейём]|это[му]?|этой|отправленн\w+)\s+(?:фото|фотограф\w*|снимок|изображени\w*)|"
    r"техник\w*\s+по\s+(?:фото|фотограф\w*|снимку)",
    re.IGNORECASE,
)

EXERCISE_IMAGE_REQUEST = re.compile(
    r"(?:"
    r"подготов\w*|сделай|сгенерир\w*|нарисуй|пришли|покаж\w*|отправ\w*|"
    r"нужн\w*|хочу|дай|создай"
    r").{0,40}(?:"
    r"фото|картин\w*|изображени\w*|иллюстрац\w*"
    r").{0,40}(?:"
    r"упражнен\w*|дрил\w*|abc|бегов\w*|размин\w*"
    r")|"
    r"(?:"
    r"фото|картин\w*|изображени\w*|иллюстрац\w*"
    r").{0,40}(?:"
    r"упражнен\w*|дрил\w*|abc|бегов\w*|размин\w*"
    r")",
    re.IGNORECASE | re.DOTALL,
)


def wants_voice_response(text: str) -> bool:
    return bool(VOICE_REQUEST.search(text))


def wants_photo_analysis(text: str) -> bool:
    if wants_exercise_images(text):
        return False
    return bool(PHOTO_ANALYSIS_REQUEST.search(text))


def wants_exercise_images(text: str) -> bool:
    return bool(EXERCISE_IMAGE_REQUEST.search(text))


def should_use_rag(text: str, mode: str) -> bool:
    if wants_photo_analysis(text):
        return False
    if mode == "rag":
        return True
    return bool(RAG_KEYWORDS.search(text))


def parse_voice_name(text: str) -> str | None:
    name = text.strip().lower()
    return name if name in VALID_VOICES else None


def parse_mode_from_text(text: str) -> str | None:
    """Parse /mode rag, /Mode/rag, /mode:voice etc."""
    raw = text.strip()
    if not raw.startswith("/"):
        return None
    body = raw.lstrip("/").lower()
    if not body.startswith("mode"):
        return None
    rest = body[4:].lstrip(":/\\-_| ")
    if not rest:
        return None
    mode = rest.split()[0].strip(":/\\-_|")
    return mode if mode in VALID_MODES else None
