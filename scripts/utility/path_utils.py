from __future__ import annotations

from pathlib import Path


def get_project_root() -> Path:
    """
    プロジェクトルートを取得する。

    想定:
    - このファイルは scripts/utility/path_utils.py に存在する
    - プロジェクトルートは scripts/ の1つ上の階層である

    Returns:
        Path:
            プロジェクトルートの絶対パス。
    """
    return Path(__file__).resolve().parents[2]


def ensure_dir(path: Path) -> None:
    """
    指定ディレクトリが存在しない場合に作成する。

    Args:
        path:
            作成対象ディレクトリ。
    """
    path.mkdir(parents=True, exist_ok=True)


def build_output_path(input_path: Path, output_dir: Path, suffix: str) -> Path:
    """
    入力ファイル名をもとに出力ファイルパスを作る。

    例:
        input_path = data/sample_theme/pdf/sample.pdf
        output_dir = data/sample_theme/text
        suffix = ".txt"

        -> data/sample_theme/text/sample.txt

    Args:
        input_path:
            入力ファイルパス。
        output_dir:
            出力先ディレクトリ。
        suffix:
            出力ファイルの拡張子。例: ".txt", ".ipynb"

    Returns:
        Path:
            出力ファイルパス。
    """
    normalized_suffix = suffix if suffix.startswith(".") else f".{suffix}"
    return output_dir / f"{input_path.stem}{normalized_suffix}"


def resolve_from_project_root(project_root: Path, path_text: str | Path) -> Path:
    """
    プロジェクトルート基準で相対パスを解決する。

    Args:
        project_root:
            プロジェクトルート。
        path_text:
            相対パスまたは絶対パス。

    Returns:
        Path:
            解決済みパス。
    """
    path = Path(path_text)

    if path.is_absolute():
        return path

    return project_root / path