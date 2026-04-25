from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime
from fnmatch import fnmatch
from pathlib import Path
import os
import shutil


# このファイルは pdf2jupternote/dumps/dump_all_files.py に置く前提
DUMPS_DIR = Path(__file__).resolve().parent
BASE_DIR = DUMPS_DIR.parent
OUTPUT_DIR = DUMPS_DIR / "output"

TIMESTAMP = datetime.now().strftime("%Y-%m-%d_%H%M%S")
DUMP_FILENAME = f"pdf2jupternote_dump_{TIMESTAMP}.txt"
TEMPLATE_FILENAME = "next_prompt_template.txt"

DUMP_PATH = OUTPUT_DIR / DUMP_FILENAME
TEMPLATE_PATH = OUTPUT_DIR / TEMPLATE_FILENAME


# 再帰探索そのものから除外するディレクトリ
SKIP_DIR_NAMES = {
    "__pycache__",
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "venv",
    "node_modules",
    ".ipynb_checkpoints",
}


# セキュリティや不要ファイルとして、一覧にも本文にも出さないファイル
SKIP_FILE_NAMES = {
    ".DS_Store",
    ".env",
}


# 一覧にも本文にも出さないファイルパターン
SKIP_FILE_GLOB_PATTERNS = {
    "*.pyc",
    "*.pyo",
    "*.log",
}


# dumps/output だけは再帰対象から除外する
SKIP_RELATIVE_PATH_PREFIXES = {
    "dumps/output",
}


# ファイルパスは表示するが、中身はダンプしない拡張子
# PDFや画像、音声、動画、圧縮ファイルなどはテキスト化せずサイズだけ記録する
# Dockerfile, .yml, .yaml はテキストとしてダンプ対象にする
CONTENT_SKIP_EXTENSIONS = {
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".bmp",
    ".tiff",
    ".ico",
    ".mp3",
    ".wav",
    ".m4a",
    ".flac",
    ".mp4",
    ".mov",
    ".avi",
    ".mkv",
    ".zip",
    ".tar",
    ".gz",
    ".7z",
    ".rar",
    ".sqlite",
    ".db",
    ".xls",
    ".xlsx",
    ".doc",
    ".docx",
    ".ppt",
    ".pptx",
}


TEXT_ENCODINGS = (
    "utf-8",
    "utf-8-sig",
    "cp932",
)


def clear_output_dir(output_dir: Path) -> None:
    """
    dumps/output を作り直す。

    古いダンプとテンプレートが残っていると、
    次回ChatGPTへ渡すときに混乱しやすいため毎回削除する。
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    for child in output_dir.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink(missing_ok=True)


def is_skipped_relative_path(rel_str: str) -> bool:
    """
    dumps/output のように、特定の相対パス配下をまとめて除外する。
    """
    for prefix in SKIP_RELATIVE_PATH_PREFIXES:
        if rel_str == prefix or rel_str.startswith(prefix + "/"):
            return True

    return False


def should_skip_dir(path: Path, root: Path) -> bool:
    """
    os.walk で中へ入らないディレクトリかどうかを判定する。
    """
    rel = path.relative_to(root)
    rel_str = rel.as_posix()

    if is_skipped_relative_path(rel_str):
        return True

    if path.name in SKIP_DIR_NAMES:
        return True

    return False


def should_skip_file(path: Path, root: Path) -> bool:
    """
    ダンプ対象から完全に除外するファイルかどうかを判定する。
    """
    rel = path.relative_to(root)
    rel_str = rel.as_posix()

    if is_skipped_relative_path(rel_str):
        return True

    if path.name in SKIP_FILE_NAMES:
        return True

    for pattern in SKIP_FILE_GLOB_PATTERNS:
        if fnmatch(rel_str, pattern) or fnmatch(path.name, pattern):
            return True

    return False


def iter_paths(root: Path) -> Iterator[Path]:
    """
    プロジェクト配下のディレクトリとファイルを安定した順序で列挙する。

    .venv や .git などは os.walk の段階で探索対象から外す。
    """
    for current_dir, dir_names, file_names in os.walk(root):
        current_path = Path(current_dir)

        kept_dir_names: list[str] = []

        for dir_name in sorted(dir_names):
            dir_path = current_path / dir_name

            if should_skip_dir(dir_path, root):
                continue

            kept_dir_names.append(dir_name)
            yield dir_path

        dir_names[:] = kept_dir_names

        for file_name in sorted(file_names):
            file_path = current_path / file_name

            if should_skip_file(file_path, root):
                continue

            yield file_path


def iter_files(root: Path) -> Iterator[Path]:
    """
    プロジェクト配下のファイルだけを列挙する。
    """
    for path in iter_paths(root):
        if path.is_file():
            yield path


def dump_tree(root: Path) -> str:
    """
    ツリー形式でプロジェクト構成を書き出す。
    """
    lines = [f"{root.name}/"]

    for path in iter_paths(root):
        rel = path.relative_to(root)
        indent = "    " * (len(rel.parts) - 1)
        suffix = "/" if path.is_dir() else ""
        lines.append(f"{indent}{rel.name}{suffix}")

    return "\n".join(lines)


def dump_path_list(root: Path) -> str:
    """
    相対パス一覧を書き出す。

    ツリー表示だけではコピペしづらい場面があるため、
    フル相対パスの一覧も併記する。
    """
    lines = [f"{root.name}/"]

    for path in iter_paths(root):
        rel = path.relative_to(root)
        rel_str = rel.as_posix()
        suffix = "/" if path.is_dir() else ""
        lines.append(f"{root.name}/{rel_str}{suffix}")

    return "\n".join(lines)


def get_file_size_text(path: Path) -> str:
    """
    ファイルサイズを読みやすい文字列にする。
    """
    size = path.stat().st_size

    if size < 1024:
        return f"{size} bytes"

    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"

    return f"{size / 1024 / 1024:.1f} MB"


def should_skip_file_content(path: Path) -> bool:
    """
    ファイル一覧には出すが、本文ダンプはしないファイルかどうかを判定する。
    """
    return path.suffix.lower() in CONTENT_SKIP_EXTENSIONS


def read_text_file(path: Path) -> str:
    """
    テキストファイルを読む。

    基本は UTF-8。
    Windows環境で作った日本語ファイルも想定して cp932 も試す。
    """
    last_error: Exception | None = None

    for encoding in TEXT_ENCODINGS:
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError as e:
            last_error = e

    return f"<binary or non-text file: {last_error}>"


def dump_file(path: Path, root: Path) -> str:
    """
    1ファイル分の内容を書き出す。
    """
    rel = path.relative_to(root)
    rel_str = rel.as_posix()

    header = (
        f"\n{'=' * 80}\n"
        f"FILE: {rel_str}\n"
        f"{'=' * 80}\n"
    )

    if should_skip_file_content(path):
        size_text = get_file_size_text(path)
        return f"{header}<content skipped: binary or data file, size={size_text}>\n"

    try:
        content = read_text_file(path)
    except Exception as e:
        content = f"<read error: {e}>"

    return f"{header}{content}\n"


def build_project_note() -> str:
    """
    ダンプファイルの先頭に入れるプロジェクト説明。
    """
    return """# PROJECT NOTE

このダンプは pdf2jupternote プロジェクトの現在状態をChatGPTへ渡すためのものです。

## 重要な前提

- docs/ はこのツールの仕様書を保管するフォルダです。
- README.md はコマンドや使い方をまとめるチートシートに近い位置づけです。
- data/ はPDF、OCR後テキスト、Jupyter Notebook化したファイルなどの作業データを置く想定です。
- scripts/ はPDFのOCR、OCRテキストからNotebook化する処理、AIクライアント関連処理を置く想定です。
- tests/ は単体テストを置く想定です。
- .env は秘密情報を含む可能性があるため、このダンプには含めません。
- dumps/output は生成物置き場のため、このダンプには含めません。

"""


def build_template_text(dump_filename: str) -> str:
    """
    次回ChatGPTへ修正依頼を出すためのテンプレートを作る。
    """
    return f"""下記の現在ソースコードを参照して、指定内容に沿ってソースコードを修正してください。

【現在のソースコードダンプ】
dumps/output/{dump_filename}

【前提】
- 現在のプロジェクト構成・既存コード・ファイル配置は、上記ダンプファイルの内容を正としてください。
- docs/ は仕様書を保管するフォルダです。
- README.md は仕様ではなく、コマンドや使い方をまとめるチートシートに近い位置づけです。
- 修正対象ファイルが複数ある場合は、関連するファイルも含めて整合性が取れるように修正してください。
- 既存の処理意図はできるだけ維持してください。
- 不明点があっても、現在の構成から最も自然な形で補完して修正してください。

【今回の修正依頼】
ここに、今回やりたい修正内容を書いてください。

例：
- docs/ に pdf2jupternote の仕様書を作成したい
- PDFをOCRして text/ に保存するスクリプトの空実装を作りたい
- OCR済みテキストを Jupyter Notebook 形式に変換する関数を作りたい
- Gemini API と接続する ai_clients 配下の空実装を作りたい
- 空実装に対応する pytest の単体テストを作りたい
- Dockerfile と docker-compose.yml を整えたい

【修正時の必須ルール】
- 必要な範囲だけ修正してください。
- 修正後のコードは、そのままコピペで使える完成形で出力してください。
- 変更が複数ファイルにまたがる場合は、ファイルごとに分けて全文を出力してください。
- import、定数、パス、実行コマンドも必要に応じて修正してください。
- 実行方法が変わる場合は、最後に実行コマンド例も記載してください。
- 可能なら、既存コードの問題点や注意点も簡潔に補足してください。
- ダウンロード形式にはせず、このチャット上にそのまま表示してください。

【OCRテキストをJupyter Notebook化する際の方針】
下記は数式を含む日本語の数学テキストをOCRしたものです。
OCRの誤認識や欠落を文脈から補い、元の文章として自然な形に復元してください。

目的：
- 元の文章を、数学的に自然で読みやすい日本語として復元する
- OCR由来の文字化け、記号崩れ、添字崩れ、改行崩れを修正する
- 必要に応じて最小限の補足を入れ、意味が通るようにする
- Jupyter Notebook の Markdown セルにそのまま貼れる形で出力する

出力ルール：
- 数式は必ずコードブロックに入れる
- コードブロック内では、Jupyter Notebook の Markdown でそのまま数式表示できる LaTeX 形式を使う
- 文中の短い数式は $...$、独立した数式は $$...$$ を用いる
- 数式以外の本文は通常の文章として自然な日本語で書く
- OCRの誤りと思われる箇所は、前後関係から最も自然な形に修正する
- 明らかに不足している部分は、数学的に不自然にならない範囲で補う
- 元の意味を変えない
- 不要な解説や感想は書かない
- 出力は復元後の本文のみとする

【出力してほしい内容】
1. 修正後のソースコード全文
2. 修正した理由
3. 実行コマンド
4. 変更点の差分を以下の形式で記載

// 削除
----------------------
削除した表現や削除したコード
----------------------

// 追加
+++++++++++++++++++++++
追加した表現や追加したコード
+++++++++++++++++++++++
"""


def main() -> None:
    clear_output_dir(OUTPUT_DIR)

    sections: list[str] = []
    sections.append(build_project_note())

    sections.append("# FILE TREE\n\n")
    sections.append(dump_tree(BASE_DIR))

    sections.append("\n\n# PATH LIST\n\n")
    sections.append(dump_path_list(BASE_DIR))

    sections.append("\n\n# FILE CONTENTS\n")

    for file_path in iter_files(BASE_DIR):
        sections.append(dump_file(file_path, BASE_DIR))

    DUMP_PATH.write_text("".join(sections), encoding="utf-8")
    TEMPLATE_PATH.write_text(build_template_text(DUMP_PATH.name), encoding="utf-8")

    print(f"dump written to     : {DUMP_PATH}")
    print(f"template written to : {TEMPLATE_PATH}")


if __name__ == "__main__":
    main()