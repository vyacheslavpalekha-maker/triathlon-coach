"""Basic configuration tests."""

import os
from unittest.mock import patch

import pytest

from config import TRIATHLON_COACH_SYSTEM_PROMPT, VALID_MODES, VALID_VOICES


def test_system_prompt_contains_triathlon():
    assert "Триатлон" in TRIATHLON_COACH_SYSTEM_PROMPT
    assert "триатлет" in TRIATHLON_COACH_SYSTEM_PROMPT.lower()


def test_valid_modes():
    assert "text" in VALID_MODES
    assert "voice" in VALID_MODES
    assert "vision" in VALID_MODES
    assert "rag" in VALID_MODES


def test_valid_voices():
    assert "alloy" in VALID_VOICES


def test_settings_from_env_missing_token():
    from config import Settings

    with patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": "", "OPENAI_API_KEY": "test"}, clear=False):
        with pytest.raises(ValueError, match="TELEGRAM_BOT_TOKEN"):
            Settings.from_env()
