from __future__ import annotations

import os
from pathlib import Path


DEFAULT_GEMINI_MODEL = "gemini-3-flash-preview"


class GeminiClientError(Exception):
    """
    Gemini APIクライアントで問題が発生した場合の例外。
    """


class GeminiClient:
    """
    Gemini APIと通信するためのクライアント。

    初期実装では、OCR済み数学テキストをGeminiへ渡し、
    Jupyter NotebookのMarkdownセルへ貼れる本文に復元する用途を想定する。
    """

    def __init__(self, api_key: str) -> None:
        """
        GeminiClientを初期化する。

        Args:
            api_key:
                Gemini APIキー。

        Raises:
            GeminiClientError:
                APIキーが不正な場合。
        """
        if not api_key.strip():
            raise GeminiClientError("Gemini API key must not be empty.")

        self.api_key = api_key
        self.model_name = os.environ.get("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)

    def restore_math_text(self, prompt: str, text: str) -> str:
        """
        OCR済みの数学テキストをGeminiで復元する。

        Args:
            prompt:
                Geminiに渡す指示文。
            text:
                OCR済みまたは抽出済みテキスト。

        Returns:
            str:
                復元後のMarkdown本文。

        Raises:
            GeminiClientError:
                Gemini API通信に失敗した場合。
        """
        if not prompt.strip():
            raise GeminiClientError("Prompt must not be empty.")

        if not text.strip():
            return ""

        request_text = build_prompt_with_input(prompt=prompt, text=text)

        try:
            from google import genai
        except ImportError as e:
            raise GeminiClientError(
                "google-genai is required to call Gemini API. "
                "Install it with: pip install google-genai"
            ) from e

        try:
            client = genai.Client(api_key=self.api_key)
            response = client.models.generate_content(
                model=self.model_name,
                contents=request_text,
            )
        except Exception as e:
            raise GeminiClientError(build_gemini_error_message(e)) from e

        response_text = getattr(response, "text", None)

        if not response_text:
            raise GeminiClientError("Gemini API response did not contain text.")

        return response_text.strip()


def build_prompt_with_input(prompt: str, text: str) -> str:
    """
    プロンプト本文にOCR本文を埋め込む。

    Args:
        prompt:
            プロンプトテンプレート。
        text:
            OCR本文。

    Returns:
        str:
            Geminiへ渡す最終プロンプト。
    """
    placeholder = "<<<OCR_TEXT>>>"

    if placeholder in prompt:
        return prompt.replace(placeholder, text)

    return f"{prompt.rstrip()}\n\n{text}"


def is_quota_or_spending_error(error_text: str) -> bool:
    """
    Gemini APIの利用上限・課金上限系エラーかどうかを判定する。

    Args:
        error_text:
            Gemini SDKやHTTPエラーから得られたエラーメッセージ。

    Returns:
        bool:
            429、RESOURCE_EXHAUSTED、spending cap、quota、rate limit などを含む場合 True。
    """
    normalized = error_text.lower()

    quota_keywords = (
        "429",
        "resource_exhausted",
        "spending cap",
        "monthly spending cap",
        "quota",
        "rate limit",
        "exceeded",
    )

    return any(keyword in normalized for keyword in quota_keywords)


def build_gemini_error_message(error: Exception) -> str:
    """
    Gemini API例外をCLI表示向けの分かりやすいメッセージに変換する。

    Args:
        error:
            Gemini SDKなどから送出された元例外。

    Returns:
        str:
            GeminiClientError に含めるメッセージ。
    """
    original_message = str(error)

    if is_quota_or_spending_error(original_message):
        return (
            "Gemini API request failed because the API quota, rate limit, "
            "or monthly spending cap was exceeded. "
            "Please check AI Studio spend settings, billing, quota, or try again later. "
            f"Original error: {original_message}"
        )

    return f"Gemini API request failed. Original error: {original_message}"


def load_gemini_api_key() -> str:
    """
    環境変数からGemini APIキーを読み込む。

    想定する環境変数:
        GEMINI_API_KEY

    Returns:
        str:
            Gemini APIキー。

    Raises:
        GeminiClientError:
            APIキーが設定されていない場合。
    """
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()

    if not api_key:
        raise GeminiClientError("Environment variable GEMINI_API_KEY is not set.")

    return api_key


def load_prompt(prompt_path: Path) -> str:
    """
    Geminiに渡すプロンプトファイルを読み込む。

    Args:
        prompt_path:
            プロンプトMarkdownファイルのパス。

    Returns:
        str:
            プロンプト本文。

    Raises:
        GeminiClientError:
            プロンプトファイルが存在しない、読み込めないなどの場合。
    """
    if not prompt_path.exists():
        raise GeminiClientError(f"Prompt file does not exist: {prompt_path}")

    if not prompt_path.is_file():
        raise GeminiClientError(f"Prompt path is not a file: {prompt_path}")

    try:
        return prompt_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as e:
        raise GeminiClientError(f"Prompt file is not UTF-8: {prompt_path}") from e
    except OSError as e:
        raise GeminiClientError(f"Failed to read prompt file: {prompt_path}") from e