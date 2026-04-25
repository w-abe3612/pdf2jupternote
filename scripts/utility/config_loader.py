from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any


REQUIRED_THEME_KEYS = frozenset(
    {
        "name",
        "pdf_dir",
        "text_dir",
        "notebook_dir",
    }
)


@dataclass(frozen=True)
class ThemeConfig:
    """
    1テーマ分の入出力設定。

    Attributes:
        name:
            テーマ名。
        pdf_dir:
            PDF入力フォルダ。
        text_dir:
            OCR済みテキスト出力フォルダ。
        notebook_dir:
            Notebook出力フォルダ。
    """

    name: str
    pdf_dir: Path
    text_dir: Path
    notebook_dir: Path


class ConfigError(Exception):
    """
    設定ファイルやテーマ設定に問題がある場合の例外。
    """


def load_config(config_path: Path) -> dict[str, Any]:
    """
    config/pdfs.json を読み込む。

    Args:
        config_path:
            設定ファイルのパス。

    Returns:
        dict[str, Any]:
            読み込んだJSON設定。

    Raises:
        ConfigError:
            設定ファイルが存在しない、JSONとして不正などの場合。
    """
    if not config_path.exists():
        raise ConfigError(f"Config file does not exist: {config_path}")

    if not config_path.is_file():
        raise ConfigError(f"Config path is not a file: {config_path}")

    try:
        loaded = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ConfigError(f"Config file is invalid JSON: {config_path}") from e
    except OSError as e:
        raise ConfigError(f"Failed to read config file: {config_path}") from e

    if not isinstance(loaded, dict):
        raise ConfigError("Config root must be a JSON object.")

    themes = loaded.get("themes")

    if not isinstance(themes, list):
        raise ConfigError("Config must contain a 'themes' list.")

    return loaded


def validate_theme_config(raw_theme: dict[str, Any]) -> None:
    """
    1テーマ分の設定に必須項目が揃っているか検証する。

    Args:
        raw_theme:
            config/pdfs.json 内の1テーマ設定。

    Raises:
        ConfigError:
            必須項目が不足している、型が不正などの場合。
    """
    if not isinstance(raw_theme, dict):
        raise ConfigError("Theme config must be a JSON object.")

    missing_keys = REQUIRED_THEME_KEYS - raw_theme.keys()

    if missing_keys:
        missing_text = ", ".join(sorted(missing_keys))
        raise ConfigError(f"Theme config is missing required keys: {missing_text}")

    for key in REQUIRED_THEME_KEYS:
        value = raw_theme[key]

        if not isinstance(value, str):
            raise ConfigError(f"Theme config value for '{key}' must be a string.")

        if not value.strip():
            raise ConfigError(f"Theme config value for '{key}' must not be empty.")


def _resolve_path(project_root: Path, path_text: str) -> Path:
    path = Path(path_text)

    if path.is_absolute():
        return path

    return project_root / path


def build_theme_config(raw_theme: dict[str, Any], project_root: Path) -> ThemeConfig:
    """
    JSONから読み込んだテーマ設定を ThemeConfig に変換する。

    Args:
        raw_theme:
            config/pdfs.json 内の1テーマ設定。
        project_root:
            プロジェクトルート。

    Returns:
        ThemeConfig:
            Path解決済みのテーマ設定。

    Raises:
        ConfigError:
            テーマ設定が不正な場合。
    """
    validate_theme_config(raw_theme)

    return ThemeConfig(
        name=raw_theme["name"],
        pdf_dir=_resolve_path(project_root, raw_theme["pdf_dir"]),
        text_dir=_resolve_path(project_root, raw_theme["text_dir"]),
        notebook_dir=_resolve_path(project_root, raw_theme["notebook_dir"]),
    )


def get_theme_config(
    config_path: Path,
    theme_name: str,
    project_root: Path,
) -> ThemeConfig:
    """
    config/pdfs.json から指定テーマの設定を取得する。

    Args:
        config_path:
            設定ファイルのパス。
        theme_name:
            取得したいテーマ名。
        project_root:
            プロジェクトルート。

    Returns:
        ThemeConfig:
            指定テーマの設定。

    Raises:
        ConfigError:
            指定テーマが存在しない、設定が不正などの場合。
    """
    config = load_config(config_path)

    for raw_theme in config["themes"]:
        if not isinstance(raw_theme, dict):
            raise ConfigError("Each theme entry must be a JSON object.")

        if raw_theme.get("name") == theme_name:
            return build_theme_config(raw_theme, project_root)

    raise ConfigError(f"Theme not found: {theme_name}")