from __future__ import annotations

from pathlib import Path
import re


PAGE_SEPARATOR_PREFIX = "===== PAGE "
PAGE_SEPARATOR_RE = re.compile(r"^===== PAGE\s+(\d+)\s+=====\s*$", re.MULTILINE)


class TextProcessingError(Exception):
    """
    OCR済みテキスト処理中に問題が発生した場合の例外。
    """


def list_text_files(text_dir: Path) -> list[Path]:
    """
    OCR済みテキストフォルダから .txt ファイル一覧を取得する。

    想定:
    - 拡張子 .txt のみ対象にする
    - ファイル名順にソートする

    Args:
        text_dir:
            OCR済みテキストフォルダ。

    Returns:
        list[Path]:
            テキストファイル一覧。

    Raises:
        TextProcessingError:
            テキストフォルダが存在しないなどの場合。
    """
    if not text_dir.exists():
        raise TextProcessingError(f"Text directory does not exist: {text_dir}")

    if not text_dir.is_dir():
        raise TextProcessingError(f"Text path is not a directory: {text_dir}")

    return sorted(
        (path for path in text_dir.iterdir() if path.is_file() and path.suffix.lower() == ".txt"),
        key=lambda path: path.name.lower(),
    )


def read_text(path: Path) -> str:
    """
    UTF-8のテキストファイルを読み込む。

    Args:
        path:
            読み込み対象ファイル。

    Returns:
        str:
            ファイル本文。

    Raises:
        TextProcessingError:
            ファイルが存在しない、読み込みできないなどの場合。
    """
    if not path.exists():
        raise TextProcessingError(f"Text file does not exist: {path}")

    if not path.is_file():
        raise TextProcessingError(f"Text path is not a file: {path}")

    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as e:
        raise TextProcessingError(f"Text file is not UTF-8: {path}") from e
    except OSError as e:
        raise TextProcessingError(f"Failed to read text file: {path}") from e


def split_pages(text: str) -> list[tuple[int, str]]:
    """
    ページ区切り付きテキストをページごとに分割する。

    入力形式:
        ===== PAGE 1 =====
        本文...

    Returns:
        list[tuple[int, str]]:
            ページ番号と本文のタプル一覧。

    Raises:
        TextProcessingError:
            ページ区切り形式が不正な場合。
    """
    matches = list(PAGE_SEPARATOR_RE.finditer(text))

    if not matches:
        raise TextProcessingError("Page separator was not found.")

    pages: list[tuple[int, str]] = []

    preamble = text[: matches[0].start()].strip()

    if preamble:
        raise TextProcessingError("Unexpected text exists before the first page separator.")

    for index, match in enumerate(matches):
        page_number = int(match.group(1))
        body_start = match.end()
        body_end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[body_start:body_end].strip()

        pages.append((page_number, body))

    return pages


def is_empty_text(text: str) -> bool:
    """
    OCR済みテキストが空扱いかどうか判定する。

    Args:
        text:
            判定対象テキスト。

    Returns:
        bool:
            空扱いなら True。
    """
    return not text.strip()