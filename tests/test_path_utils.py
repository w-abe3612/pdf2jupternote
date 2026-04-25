from __future__ import annotations

from pathlib import Path

from utility.path_utils import (
    build_output_path,
    ensure_dir,
    get_project_root,
    resolve_from_project_root,
)


def test_get_project_root_returns_project_root() -> None:
    project_root = get_project_root()

    assert (project_root / "scripts").exists()
    assert (project_root / "docs").exists()


def test_ensure_dir_creates_directory(tmp_path: Path) -> None:
    target_dir = tmp_path / "data" / "sample_theme" / "text"

    ensure_dir(target_dir)

    assert target_dir.exists()
    assert target_dir.is_dir()


def test_build_output_path_replaces_suffix(tmp_path: Path) -> None:
    input_path = tmp_path / "data" / "sample_theme" / "pdf" / "sample.pdf"
    output_dir = tmp_path / "data" / "sample_theme" / "text"

    output_path = build_output_path(input_path, output_dir, ".txt")

    assert output_path == output_dir / "sample.txt"


def test_build_output_path_accepts_suffix_without_dot(tmp_path: Path) -> None:
    input_path = tmp_path / "data" / "sample_theme" / "text" / "sample.txt"
    output_dir = tmp_path / "data" / "sample_theme" / "notebooks"

    output_path = build_output_path(input_path, output_dir, "ipynb")

    assert output_path == output_dir / "sample.ipynb"


def test_resolve_from_project_root_resolves_relative_path(tmp_path: Path) -> None:
    project_root = tmp_path

    resolved = resolve_from_project_root(project_root, "config/pdfs.json")

    assert resolved == project_root / "config" / "pdfs.json"


def test_resolve_from_project_root_keeps_absolute_path(tmp_path: Path) -> None:
    project_root = tmp_path / "project"
    absolute_path = tmp_path / "outside" / "file.txt"

    resolved = resolve_from_project_root(project_root, absolute_path)

    assert resolved == absolute_path