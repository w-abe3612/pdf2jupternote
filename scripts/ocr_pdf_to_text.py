from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

from utility.config_loader import ThemeConfig, get_theme_config
from utility.path_utils import build_output_path, ensure_dir, get_project_root
from utility.pdf_utils import (
    build_page_separated_text,
    extract_text_by_page,
    list_pdf_files,
    save_text,
)


DEFAULT_CONFIG_PATH = Path("config/pdfs.json")


def log(message: str) -> None:
    """
    CLI実行時の進捗を即時表示する。

    Docker実行時でも進捗が見えるように flush=True を使う。
    """
    print(message, flush=True)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """
    PDFをテキスト化するCLI引数を解析する。

    Args:
        argv:
            テスト時に任意の引数を渡すための引数。
            None の場合はコマンドライン引数を使用する。

    Returns:
        argparse.Namespace:
            theme を含む引数オブジェクト。
    """
    parser = argparse.ArgumentParser(
        description="Convert PDF files in a theme directory to page-separated text files."
    )
    parser.add_argument(
        "--theme",
        required=True,
        help="Theme name defined in config/pdfs.json.",
    )
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG_PATH),
        help="Path to config JSON. Default: config/pdfs.json",
    )

    return parser.parse_args(argv)


def convert_pdf_to_text_file(pdf_path: Path, output_path: Path) -> None:
    """
    1つのPDFファイルをページ区切り付きテキストファイルへ変換する。

    Args:
        pdf_path:
            入力PDFファイルのパス。
        output_path:
            出力テキストファイルのパス。
    """
    log(f"[PDF] extracting text: {pdf_path}")

    pages = extract_text_by_page(pdf_path)

    log(f"[PDF] extracted pages={len(pages)} file={pdf_path.name}")

    text = build_page_separated_text(pages)
    save_text(text, output_path)

    log(f"[SAVE] text saved: {output_path}")


def run_ocr_for_theme(theme_config: ThemeConfig) -> None:
    """
    指定テーマ内のPDFをすべてテキスト化する。

    処理:
    1. pdf_dir からPDF一覧を取得する
    2. PDFごとにページ単位でテキスト抽出する
    3. ページ区切り付きテキストへ変換する
    4. text_dir に .txt として保存する

    Args:
        theme_config:
            config/pdfs.json から取得したテーマ設定。
    """
    log(f"[START] ocr_pdf_to_text theme={theme_config.name}")
    log(f"[INPUT] pdf_dir={theme_config.pdf_dir}")
    log(f"[OUTPUT] text_dir={theme_config.text_dir}")

    ensure_dir(theme_config.text_dir)

    pdf_files = list_pdf_files(theme_config.pdf_dir)
    total_files = len(pdf_files)

    log(f"[FILES] pdf files={total_files}")

    for index, pdf_path in enumerate(pdf_files, start=1):
        output_path = build_output_path(
            input_path=pdf_path,
            output_dir=theme_config.text_dir,
            suffix=".txt",
        )

        log(f"[PDF] {index}/{total_files} processing: {pdf_path.name}")

        convert_pdf_to_text_file(pdf_path=pdf_path, output_path=output_path)

    log(f"[DONE] ocr_pdf_to_text theme={theme_config.name}")


def main(argv: Sequence[str] | None = None) -> None:
    """
    PDFテキスト化CLIのエントリーポイント。

    Args:
        argv:
            テスト用の任意引数。
            None の場合はコマンドライン引数を使用する。
    """
    args = parse_args(argv)

    try:
        project_root = get_project_root()
        config_path = project_root / args.config

        log(f"[START] command=ocr_pdf_to_text theme={args.theme}")

        theme_config = get_theme_config(
            config_path=config_path,
            theme_name=args.theme,
            project_root=project_root,
        )

        run_ocr_for_theme(theme_config)

        log("[DONE] command=ocr_pdf_to_text")
    except KeyboardInterrupt:
        log("[INTERRUPTED] ocr_pdf_to_text was stopped by Ctrl+C")
        raise SystemExit(130)


if __name__ == "__main__":
    main()