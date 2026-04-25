from __future__ import annotations

from pathlib import Path

import pytest

from utility.pdf_utils import (
    PdfProcessingError,
    build_page_separated_text,
    list_pdf_files,
    save_text,
)


def test_list_pdf_files_returns_sorted_pdf_files_only(tmp_path: Path) -> None:
    pdf_dir = tmp_path / "pdf"
    pdf_dir.mkdir()

    (pdf_dir / "b.pdf").write_text("dummy", encoding="utf-8")
    (pdf_dir / "a.pdf").write_text("dummy", encoding="utf-8")
    (pdf_dir / "memo.txt").write_text("not pdf", encoding="utf-8")

    pdf_files = list_pdf_files(pdf_dir)

    assert [path.name for path in pdf_files] == ["a.pdf", "b.pdf"]


def test_list_pdf_files_raises_when_directory_does_not_exist(tmp_path: Path) -> None:
    pdf_dir = tmp_path / "missing_pdf"

    with pytest.raises(PdfProcessingError):
        list_pdf_files(pdf_dir)


def test_list_pdf_files_raises_when_no_pdf_exists(tmp_path: Path) -> None:
    pdf_dir = tmp_path / "pdf"
    pdf_dir.mkdir()
    (pdf_dir / "memo.txt").write_text("not pdf", encoding="utf-8")

    with pytest.raises(PdfProcessingError):
        list_pdf_files(pdf_dir)


def test_build_page_separated_text_builds_expected_format() -> None:
    pages = [
        "1ページ目の本文",
        "2ページ目の本文",
    ]

    text = build_page_separated_text(pages)

    assert "===== PAGE 1 =====" in text
    assert "1ページ目の本文" in text
    assert "===== PAGE 2 =====" in text
    assert "2ページ目の本文" in text


def test_build_page_separated_text_handles_empty_page() -> None:
    pages = [
        "1ページ目の本文",
        "",
    ]

    text = build_page_separated_text(pages)

    assert "===== PAGE 1 =====" in text
    assert "1ページ目の本文" in text
    assert "===== PAGE 2 =====" in text


def test_save_text_writes_utf8_text(tmp_path: Path) -> None:
    output_path = tmp_path / "text" / "sample.txt"
    output_path.parent.mkdir(parents=True)

    save_text("日本語の本文", output_path)

    assert output_path.read_text(encoding="utf-8") == "日本語の本文"