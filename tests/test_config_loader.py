from __future__ import annotations

import json
from pathlib import Path

import pytest

from utility.config_loader import (
    ConfigError,
    ThemeConfig,
    build_theme_config,
    get_theme_config,
    load_config,
    validate_theme_config,
)


def write_config(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def test_load_config_reads_json(tmp_path: Path) -> None:
    config_path = tmp_path / "config" / "pdfs.json"
    write_config(
        config_path,
        {
            "themes": [
                {
                    "name": "sample_theme",
                    "pdf_dir": "data/sample_theme/pdf",
                    "text_dir": "data/sample_theme/text",
                    "notebook_dir": "data/sample_theme/notebooks",
                }
            ]
        },
    )

    config = load_config(config_path)

    assert config["themes"][0]["name"] == "sample_theme"


def test_load_config_raises_when_file_does_not_exist(tmp_path: Path) -> None:
    config_path = tmp_path / "config" / "missing.json"

    with pytest.raises(ConfigError):
        load_config(config_path)


def test_validate_theme_config_accepts_required_keys() -> None:
    raw_theme = {
        "name": "sample_theme",
        "pdf_dir": "data/sample_theme/pdf",
        "text_dir": "data/sample_theme/text",
        "notebook_dir": "data/sample_theme/notebooks",
    }

    validate_theme_config(raw_theme)


def test_validate_theme_config_raises_when_required_key_is_missing() -> None:
    raw_theme = {
        "name": "sample_theme",
        "pdf_dir": "data/sample_theme/pdf",
        "text_dir": "data/sample_theme/text",
    }

    with pytest.raises(ConfigError):
        validate_theme_config(raw_theme)


def test_build_theme_config_resolves_paths_from_project_root(tmp_path: Path) -> None:
    project_root = tmp_path
    raw_theme = {
        "name": "sample_theme",
        "pdf_dir": "data/sample_theme/pdf",
        "text_dir": "data/sample_theme/text",
        "notebook_dir": "data/sample_theme/notebooks",
    }

    theme_config = build_theme_config(raw_theme, project_root)

    assert isinstance(theme_config, ThemeConfig)
    assert theme_config.name == "sample_theme"
    assert theme_config.pdf_dir == project_root / "data/sample_theme/pdf"
    assert theme_config.text_dir == project_root / "data/sample_theme/text"
    assert theme_config.notebook_dir == project_root / "data/sample_theme/notebooks"


def test_get_theme_config_returns_matching_theme(tmp_path: Path) -> None:
    project_root = tmp_path
    config_path = tmp_path / "config" / "pdfs.json"
    write_config(
        config_path,
        {
            "themes": [
                {
                    "name": "sample_theme",
                    "pdf_dir": "data/sample_theme/pdf",
                    "text_dir": "data/sample_theme/text",
                    "notebook_dir": "data/sample_theme/notebooks",
                },
                {
                    "name": "another_theme",
                    "pdf_dir": "data/another_theme/pdf",
                    "text_dir": "data/another_theme/text",
                    "notebook_dir": "data/another_theme/notebooks",
                },
            ]
        },
    )

    theme_config = get_theme_config(
        config_path=config_path,
        theme_name="another_theme",
        project_root=project_root,
    )

    assert theme_config.name == "another_theme"
    assert theme_config.pdf_dir == project_root / "data/another_theme/pdf"


def test_get_theme_config_raises_when_theme_is_missing(tmp_path: Path) -> None:
    project_root = tmp_path
    config_path = tmp_path / "config" / "pdfs.json"
    write_config(
        config_path,
        {
            "themes": [
                {
                    "name": "sample_theme",
                    "pdf_dir": "data/sample_theme/pdf",
                    "text_dir": "data/sample_theme/text",
                    "notebook_dir": "data/sample_theme/notebooks",
                }
            ]
        },
    )

    with pytest.raises(ConfigError):
        get_theme_config(
            config_path=config_path,
            theme_name="missing_theme",
            project_root=project_root,
        )