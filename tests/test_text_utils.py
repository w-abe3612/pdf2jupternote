from __future__ import annotations

from pathlib import Path

import pytest

from utility.text_utils import (
    TextProcessingError,
    is_empty_text,
    list_text_files,
    read_text,
    split_pages,
)


def test_list_text_files_returns_sorted_txt_files_only(tmp_path: Path) -> None:
    text_dir = tmp_path / "text"
    text_dir.mkdir()

    (text_dir / "b.txt").write_text("B", encoding="utf-8")
    (text_dir / "a.txt").write_text("A", encoding="utf-8")
    (text_dir / "memo.md").write_text("markdown", encoding="utf-8")

    text_files = list_text_files(text_dir)

    assert [path.name for path in text_files] == ["a.txt", "b.txt"]


def test_list_text_files_raises_when_directory_does_not_exist(tmp_path: Path) -> None:
    text_dir = tmp_path / "missing_text"

    with pytest.raises(TextProcessingError):
        list_text_files(text_dir)


def test_read_text_reads_utf8_file(tmp_path: Path) -> None:
    text_path = tmp_path / "sample.txt"
    text_path.write_text("日本語の本文", encoding="utf-8")

    text = read_text(text_path)

    assert text == "日本語の本文"


def test_read_text_raises_when_file_does_not_exist(tmp_path: Path) -> None:
    text_path = tmp_path / "missing.txt"

    with pytest.raises(TextProcessingError):
        read_text(text_path)


def test_split_pages_splits_page_separated_text() -> None:
    text = """===== PAGE 1 =====
1ページ目の本文

===== PAGE 2 =====
2ページ目の本文
"""

    pages = split_pages(text)

    assert pages == [
        (1, "1ページ目の本文"),
        (2, "2ページ目の本文"),
    ]


def test_split_pages_raises_when_page_separator_is_missing() -> None:
    text = "ページ区切りがない本文"

    with pytest.raises(TextProcessingError):
        split_pages(text)


def test_is_empty_text_returns_true_for_blank_text() -> None:
    assert is_empty_text("")
    assert is_empty_text("   \n\t  ")


def test_is_empty_text_returns_false_for_non_empty_text() -> None:
    text = """===== PAGE 1 =====
本文があります
"""

    assert not is_empty_text(text)