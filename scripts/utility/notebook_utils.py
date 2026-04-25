from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
from typing import Any


NotebookCell = dict[str, Any]
NotebookDocument = dict[str, Any]


class NotebookProcessingError(Exception):
    """
    Notebook生成または保存で問題が発生した場合の例外。
    """


def build_metadata_cell(
    theme_name: str,
    source_name: str,
    mode: str,
    gemini_used: bool,
) -> NotebookCell:
    """
    Notebook先頭に置くメタ情報Markdownセルを作る。

    メタ情報には以下を含める想定。
    - テーマ名
    - 元ファイル名
    - 生成日時
    - 変換モード
    - Gemini使用有無

    Args:
        theme_name:
            テーマ名。
        source_name:
            元PDF名または元テキスト名。
        mode:
            変換モード。local または gemini。
        gemini_used:
            Geminiを使用したかどうか。

    Returns:
        NotebookCell:
            Jupyter Notebook Markdownセル。
    """
    title = Path(source_name).stem
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    gemini_text = str(gemini_used).lower()

    source = (
        f"# {title}\n\n"
        f"- Theme: {theme_name}\n"
        f"- Source: {source_name}\n"
        f"- Generated at: {generated_at}\n"
        f"- Mode: {mode}\n"
        f"- Gemini: {gemini_text}"
    )

    return build_markdown_cell(source)


def build_markdown_cell(source: str) -> NotebookCell:
    """
    Markdownセルを作る。

    Args:
        source:
            Markdownセル本文。

    Returns:
        NotebookCell:
            Jupyter Notebook Markdownセル。
    """
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": source,
    }


def build_notebook(cells: list[NotebookCell]) -> NotebookDocument:
    """
    Markdownセル一覧からJupyter Notebook形式のJSONを作る。

    Args:
        cells:
            Notebookに含めるセル一覧。

    Returns:
        NotebookDocument:
            Jupyter Notebook v4 形式の辞書。
    """
    return {
        "cells": cells,
        "metadata": {},
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def save_notebook(notebook: NotebookDocument, output_path: Path) -> None:
    """
    Notebook JSONを .ipynb として保存する。

    Args:
        notebook:
            Jupyter Notebook形式の辞書。
        output_path:
            出力ファイルパス。

    Raises:
        NotebookProcessingError:
            保存できない場合。
    """
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(notebook, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError as e:
        raise NotebookProcessingError(f"Failed to save notebook: {output_path}") from e