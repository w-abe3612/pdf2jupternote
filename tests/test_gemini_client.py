from __future__ import annotations

from pathlib import Path

import pytest

from ai_clients.gemini_client import (
    GeminiClientError,
    build_gemini_error_message,
    is_quota_or_spending_error,
    load_gemini_api_key,
    load_prompt,
)


def test_load_gemini_api_key_reads_environment_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-api-key")

    api_key = load_gemini_api_key()

    assert api_key == "dummy-api-key"


def test_load_gemini_api_key_raises_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(GeminiClientError):
        load_gemini_api_key()


def test_load_prompt_reads_prompt_file(tmp_path: Path) -> None:
    prompt_path = tmp_path / "restore_math_text.md"
    prompt_path.write_text("OCR本文を復元してください。", encoding="utf-8")

    prompt = load_prompt(prompt_path)

    assert prompt == "OCR本文を復元してください。"


def test_load_prompt_raises_when_file_does_not_exist(tmp_path: Path) -> None:
    prompt_path = tmp_path / "missing_prompt.md"

    with pytest.raises(GeminiClientError):
        load_prompt(prompt_path)


def test_is_quota_or_spending_error_detects_429_resource_exhausted() -> None:
    error_text = (
        "429 RESOURCE_EXHAUSTED. "
        "Your project has exceeded its monthly spending cap."
    )

    assert is_quota_or_spending_error(error_text)


def test_is_quota_or_spending_error_detects_quota_message() -> None:
    error_text = "Quota exceeded. Please try again later."

    assert is_quota_or_spending_error(error_text)


def test_is_quota_or_spending_error_returns_false_for_general_error() -> None:
    error_text = "Something went wrong."

    assert not is_quota_or_spending_error(error_text)


def test_build_gemini_error_message_includes_original_error_for_spending_cap() -> None:
    original_error = RuntimeError(
        "429 RESOURCE_EXHAUSTED. "
        "Your project has exceeded its monthly spending cap."
    )

    message = build_gemini_error_message(original_error)

    assert "monthly spending cap" in message
    assert "quota" in message.lower() or "rate limit" in message.lower()
    assert "Original error:" in message
    assert "429 RESOURCE_EXHAUSTED" in message


def test_build_gemini_error_message_includes_original_error_for_general_error() -> None:
    original_error = RuntimeError("network error")

    message = build_gemini_error_message(original_error)

    assert "Gemini API request failed." in message
    assert "Original error: network error" in message