from __future__ import annotations

import json
from pathlib import Path

from utility.notebook_utils import (
    build_markdown_cell,
    build_metadata_cell,
    build_notebook,
    save_notebook,
)


def test_build_markdown_cell_creates_markdown_cell() -> None:
    cell = build_markdown_cell("本文です")

    assert cell["cell_type"] == "markdown"
    assert cell["metadata"] == {}
    assert cell["source"] == "本文です"


def test_build_metadata_cell_contains_required_information() -> None:
    cell = build_metadata_cell(
        theme_name="sample_theme",
        source_name="sample.txt",
        mode="local",
        gemini_used=False,
    )

    assert cell["cell_type"] == "markdown"
    assert "# sample" in cell["source"]
    assert "Theme: sample_theme" in cell["source"]
    assert "Source: sample.txt" in cell["source"]
    assert "Mode: local" in cell["source"]
    assert "Gemini: false" in cell["source"]


def test_build_notebook_creates_notebook_v4_document() -> None:
    cells = [
        build_markdown_cell("本文1"),
        build_markdown_cell("本文2"),
    ]

    notebook = build_notebook(cells)

    assert notebook["nbformat"] == 4
    assert "nbformat_minor" in notebook
    assert notebook["cells"] == cells
    assert "metadata" in notebook


def test_save_notebook_writes_ipynb_json(tmp_path: Path) -> None:
    output_path = tmp_path / "notebooks" / "sample.ipynb"
    output_path.parent.mkdir(parents=True)

    notebook = build_notebook([build_markdown_cell("本文です")])

    save_notebook(notebook, output_path)

    saved = json.loads(output_path.read_text(encoding="utf-8"))

    assert saved["nbformat"] == 4
    assert saved["cells"][0]["cell_type"] == "markdown"
    assert saved["cells"][0]["source"] == "本文です"