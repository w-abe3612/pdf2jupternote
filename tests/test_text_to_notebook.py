from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

import text_to_notebook
from ai_clients.gemini_client import GeminiClientError
from utility.config_loader import ThemeConfig


class FakeGeminiClient:
    """
    Gemini API通信を行わないテスト用クライアント。
    """

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def restore_math_text(self, prompt: str, text: str) -> str:
        self.calls.append((prompt, text))
        return f"復元済み: {text}"


class ErrorGeminiClient:
    """
    Gemini APIエラーを再現するテスト用クライアント。
    """

    def restore_math_text(self, prompt: str, text: str) -> str:
        raise GeminiClientError(
            "Gemini API request failed because the API quota, rate limit, "
            "or monthly spending cap was exceeded. Original error: 429 RESOURCE_EXHAUSTED"
        )


def test_parse_args_accepts_theme_and_local_mode() -> None:
    args = text_to_notebook.parse_args(
        [
            "--theme",
            "sample_theme",
            "--mode",
            "local",
        ]
    )

    assert args.theme == "sample_theme"
    assert args.mode == "local"


def test_parse_args_defaults_to_local_mode() -> None:
    args = text_to_notebook.parse_args(
        [
            "--theme",
            "sample_theme",
        ]
    )

    assert args.theme == "sample_theme"
    assert args.mode == "local"


def test_parse_args_accepts_only_file_and_max_files() -> None:
    args = text_to_notebook.parse_args(
        [
            "--theme",
            "sample_theme",
            "--mode",
            "gemini",
            "--only-file",
            "sample.txt",
            "--max-files",
            "1",
        ]
    )

    assert args.theme == "sample_theme"
    assert args.mode == "gemini"
    assert args.only_file == "sample.txt"
    assert args.max_files == 1


def test_parse_args_rejects_invalid_max_files() -> None:
    with pytest.raises(SystemExit):
        text_to_notebook.parse_args(
            [
                "--theme",
                "sample_theme",
                "--max-files",
                "0",
            ]
        )


def test_select_text_files_returns_all_when_no_filter(tmp_path: Path) -> None:
    text_files = [
        tmp_path / "a.txt",
        tmp_path / "b.txt",
    ]

    selected = text_to_notebook.select_text_files(text_files)

    assert selected == text_files


def test_select_text_files_filters_by_only_file(tmp_path: Path) -> None:
    text_files = [
        tmp_path / "a.txt",
        tmp_path / "b.txt",
    ]

    selected = text_to_notebook.select_text_files(
        text_files=text_files,
        only_file="b.txt",
    )

    assert selected == [tmp_path / "b.txt"]


def test_select_text_files_accepts_path_like_only_file(tmp_path: Path) -> None:
    text_files = [
        tmp_path / "a.txt",
        tmp_path / "b.txt",
    ]

    selected = text_to_notebook.select_text_files(
        text_files=text_files,
        only_file="data/sample_theme/text/b.txt",
    )

    assert selected == [tmp_path / "b.txt"]


def test_select_text_files_raises_when_only_file_is_missing(tmp_path: Path) -> None:
    text_files = [
        tmp_path / "a.txt",
        tmp_path / "b.txt",
    ]

    with pytest.raises(FileNotFoundError):
        text_to_notebook.select_text_files(
            text_files=text_files,
            only_file="missing.txt",
        )


def test_select_text_files_filters_by_max_files(tmp_path: Path) -> None:
    text_files = [
        tmp_path / "a.txt",
        tmp_path / "b.txt",
        tmp_path / "c.txt",
    ]

    selected = text_to_notebook.select_text_files(
        text_files=text_files,
        max_files=2,
    )

    assert selected == [
        tmp_path / "a.txt",
        tmp_path / "b.txt",
    ]


def test_select_text_files_applies_only_file_then_max_files(tmp_path: Path) -> None:
    text_files = [
        tmp_path / "a.txt",
        tmp_path / "b.txt",
        tmp_path / "c.txt",
    ]

    selected = text_to_notebook.select_text_files(
        text_files=text_files,
        only_file="b.txt",
        max_files=1,
    )

    assert selected == [tmp_path / "b.txt"]


def test_convert_text_to_markdown_cells_local_creates_cells_per_page() -> None:
    text = """===== PAGE 1 =====
1ページ目の本文

===== PAGE 2 =====
2ページ目の本文
"""

    cells = text_to_notebook.convert_text_to_markdown_cells_local(text)

    assert len(cells) == 2
    assert cells[0]["cell_type"] == "markdown"
    assert cells[0]["source"] == "1ページ目の本文"
    assert cells[1]["source"] == "2ページ目の本文"


def test_convert_text_to_markdown_cells_gemini_uses_client_per_page() -> None:
    text = """===== PAGE 1 =====
1ページ目のOCR本文

===== PAGE 2 =====
2ページ目のOCR本文
"""
    fake_client = FakeGeminiClient()
    prompt = "OCR本文を復元してください。"

    cells = text_to_notebook.convert_text_to_markdown_cells_gemini(
        text=text,
        gemini_client=fake_client,  # type: ignore[arg-type]
        prompt=prompt,
    )

    assert len(fake_client.calls) == 2
    assert fake_client.calls[0] == (prompt, "1ページ目のOCR本文")
    assert fake_client.calls[1] == (prompt, "2ページ目のOCR本文")
    assert cells[0]["source"] == "復元済み: 1ページ目のOCR本文"
    assert cells[1]["source"] == "復元済み: 2ページ目のOCR本文"


def test_convert_text_to_markdown_cells_gemini_reraises_client_error() -> None:
    text = """===== PAGE 1 =====
OCR本文
"""

    with pytest.raises(GeminiClientError):
        text_to_notebook.convert_text_to_markdown_cells_gemini(
            text=text,
            gemini_client=ErrorGeminiClient(),  # type: ignore[arg-type]
            prompt="復元してください。",
        )


def test_convert_text_file_to_notebook_local_writes_ipynb(tmp_path: Path) -> None:
    text_path = tmp_path / "text" / "sample.txt"
    output_path = tmp_path / "notebooks" / "sample.ipynb"
    text_path.parent.mkdir(parents=True)
    output_path.parent.mkdir(parents=True)

    text_path.write_text(
        """===== PAGE 1 =====
1ページ目の本文
""",
        encoding="utf-8",
    )

    text_to_notebook.convert_text_file_to_notebook(
        text_path=text_path,
        output_path=output_path,
        theme_name="sample_theme",
        mode="local",
    )

    notebook = json.loads(output_path.read_text(encoding="utf-8"))

    assert notebook["nbformat"] == 4
    assert notebook["cells"][0]["cell_type"] == "markdown"
    assert "Theme: sample_theme" in notebook["cells"][0]["source"]
    assert notebook["cells"][1]["source"] == "1ページ目の本文"


def test_convert_text_file_to_notebook_gemini_writes_restored_ipynb(tmp_path: Path) -> None:
    text_path = tmp_path / "text" / "sample.txt"
    output_path = tmp_path / "notebooks" / "sample.ipynb"
    text_path.parent.mkdir(parents=True)
    output_path.parent.mkdir(parents=True)

    text_path.write_text(
        """===== PAGE 1 =====
OCRされた本文
""",
        encoding="utf-8",
    )

    fake_client = FakeGeminiClient()

    text_to_notebook.convert_text_file_to_notebook(
        text_path=text_path,
        output_path=output_path,
        theme_name="sample_theme",
        mode="gemini",
        gemini_client=fake_client,  # type: ignore[arg-type]
        prompt="復元してください。",
    )

    notebook = json.loads(output_path.read_text(encoding="utf-8"))

    assert notebook["cells"][1]["source"] == "復元済み: OCRされた本文"


def test_convert_text_file_to_notebook_skips_empty_text(tmp_path: Path) -> None:
    text_path = tmp_path / "text" / "empty.txt"
    output_path = tmp_path / "notebooks" / "empty.ipynb"
    text_path.parent.mkdir(parents=True)
    output_path.parent.mkdir(parents=True)

    text_path.write_text("   \n", encoding="utf-8")

    text_to_notebook.convert_text_file_to_notebook(
        text_path=text_path,
        output_path=output_path,
        theme_name="sample_theme",
        mode="local",
    )

    assert not output_path.exists()


def test_run_text_to_notebook_for_theme_local_creates_notebooks(tmp_path: Path) -> None:
    text_dir = tmp_path / "data" / "sample_theme" / "text"
    notebook_dir = tmp_path / "data" / "sample_theme" / "notebooks"
    text_dir.mkdir(parents=True)

    (text_dir / "sample.txt").write_text(
        """===== PAGE 1 =====
本文です
""",
        encoding="utf-8",
    )

    theme_config = ThemeConfig(
        name="sample_theme",
        pdf_dir=tmp_path / "data" / "sample_theme" / "pdf",
        text_dir=text_dir,
        notebook_dir=notebook_dir,
    )

    text_to_notebook.run_text_to_notebook_for_theme(
        theme_config=theme_config,
        mode="local",
    )

    output_path = notebook_dir / "sample.ipynb"

    assert output_path.exists()


def test_run_text_to_notebook_for_theme_only_file_creates_selected_notebook(
    tmp_path: Path,
) -> None:
    text_dir = tmp_path / "data" / "sample_theme" / "text"
    notebook_dir = tmp_path / "data" / "sample_theme" / "notebooks"
    text_dir.mkdir(parents=True)

    (text_dir / "a.txt").write_text(
        """===== PAGE 1 =====
A
""",
        encoding="utf-8",
    )
    (text_dir / "b.txt").write_text(
        """===== PAGE 1 =====
B
""",
        encoding="utf-8",
    )

    theme_config = ThemeConfig(
        name="sample_theme",
        pdf_dir=tmp_path / "data" / "sample_theme" / "pdf",
        text_dir=text_dir,
        notebook_dir=notebook_dir,
    )

    text_to_notebook.run_text_to_notebook_for_theme(
        theme_config=theme_config,
        mode="local",
        only_file="b.txt",
    )

    assert not (notebook_dir / "a.ipynb").exists()
    assert (notebook_dir / "b.ipynb").exists()


def test_run_text_to_notebook_for_theme_max_files_creates_limited_notebooks(
    tmp_path: Path,
) -> None:
    text_dir = tmp_path / "data" / "sample_theme" / "text"
    notebook_dir = tmp_path / "data" / "sample_theme" / "notebooks"
    text_dir.mkdir(parents=True)

    (text_dir / "a.txt").write_text(
        """===== PAGE 1 =====
A
""",
        encoding="utf-8",
    )
    (text_dir / "b.txt").write_text(
        """===== PAGE 1 =====
B
""",
        encoding="utf-8",
    )

    theme_config = ThemeConfig(
        name="sample_theme",
        pdf_dir=tmp_path / "data" / "sample_theme" / "pdf",
        text_dir=text_dir,
        notebook_dir=notebook_dir,
    )

    text_to_notebook.run_text_to_notebook_for_theme(
        theme_config=theme_config,
        mode="local",
        max_files=1,
    )

    assert (notebook_dir / "a.ipynb").exists()
    assert not (notebook_dir / "b.ipynb").exists()


def test_run_text_to_notebook_for_theme_gemini_uses_mocked_dependencies(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    text_dir = tmp_path / "data" / "sample_theme" / "text"
    notebook_dir = tmp_path / "data" / "sample_theme" / "notebooks"
    prompt_path = tmp_path / "restore_math_text.md"
    text_dir.mkdir(parents=True)
    prompt_path.write_text("復元してください。", encoding="utf-8")

    (text_dir / "sample.txt").write_text(
        """===== PAGE 1 =====
OCR本文
""",
        encoding="utf-8",
    )

    theme_config = ThemeConfig(
        name="sample_theme",
        pdf_dir=tmp_path / "data" / "sample_theme" / "pdf",
        text_dir=text_dir,
        notebook_dir=notebook_dir,
    )

    monkeypatch.setattr(text_to_notebook, "load_gemini_api_key", lambda: "dummy-api-key")
    monkeypatch.setattr(text_to_notebook, "load_prompt", lambda path: "復元してください。")
    monkeypatch.setattr(text_to_notebook, "GeminiClient", lambda api_key: FakeGeminiClient())

    text_to_notebook.run_text_to_notebook_for_theme(
        theme_config=theme_config,
        mode="gemini",
        prompt_path=prompt_path,
    )

    output_path = notebook_dir / "sample.ipynb"
    notebook: dict[str, Any] = json.loads(output_path.read_text(encoding="utf-8"))

    assert output_path.exists()
    assert notebook["cells"][1]["source"] == "復元済み: OCR本文"


def test_main_exits_without_traceback_when_gemini_client_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    config_path = tmp_path / "config" / "pdfs.json"
    prompt_path = tmp_path / "prompt.md"
    text_dir = tmp_path / "data" / "sample_theme" / "text"
    notebook_dir = tmp_path / "data" / "sample_theme" / "notebooks"
    text_dir.mkdir(parents=True)
    config_path.parent.mkdir(parents=True)
    prompt_path.write_text("復元してください。", encoding="utf-8")

    config_path.write_text(
        """
{
  "themes": [
    {
      "name": "sample_theme",
      "pdf_dir": "data/sample_theme/pdf",
      "text_dir": "data/sample_theme/text",
      "notebook_dir": "data/sample_theme/notebooks"
    }
  ]
}
""",
        encoding="utf-8",
    )

    (text_dir / "sample.txt").write_text(
        """===== PAGE 1 =====
OCR本文
""",
        encoding="utf-8",
    )

    monkeypatch.setattr(text_to_notebook, "get_project_root", lambda: tmp_path)
    monkeypatch.setattr(text_to_notebook, "load_gemini_api_key", lambda: "dummy-api-key")
    monkeypatch.setattr(text_to_notebook, "load_prompt", lambda path: "復元してください。")
    monkeypatch.setattr(text_to_notebook, "GeminiClient", lambda api_key: ErrorGeminiClient())

    with pytest.raises(SystemExit) as exc_info:
        text_to_notebook.main(
            [
                "--theme",
                "sample_theme",
                "--mode",
                "gemini",
                "--config",
                str(config_path.relative_to(tmp_path)),
                "--prompt",
                str(prompt_path.relative_to(tmp_path)),
            ]
        )

    captured = capsys.readouterr()

    assert exc_info.value.code == 1
    assert "[ERROR]" in captured.out
    assert "monthly spending cap" in captured.out
    assert not (notebook_dir / "sample.ipynb").exists()