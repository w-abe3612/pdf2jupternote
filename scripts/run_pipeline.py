from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from utility.config_loader import get_theme_config
from utility.path_utils import get_project_root


DEFAULT_CONFIG_PATH = Path("config/pdfs.json")
DEFAULT_PROMPT_PATH = Path("scripts/ai_clients/prompts/restore_math_text.md")
ConvertMode = Literal["local", "gemini"]


def log(message: str) -> None:
    """
    CLI実行時の進捗を即時表示する。

    Docker実行時でも進捗が見えるように flush=True を使う。
    """
    print(message, flush=True)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """
    PDFテキスト化からNotebook生成までを一括実行するCLI引数を解析する。

    Args:
        argv:
            テスト時に任意の引数を渡すための引数。
            None の場合はコマンドライン引数を使用する。

    Returns:
        argparse.Namespace:
            theme, mode, config, prompt を含む引数オブジェクト。
    """
    parser = argparse.ArgumentParser(
        description="Run PDF-to-text and text-to-notebook pipeline."
    )
    parser.add_argument(
        "--theme",
        required=True,
        help="Theme name defined in config/pdfs.json.",
    )
    parser.add_argument(
        "--mode",
        choices=("local", "gemini"),
        default="local",
        help="Conversion mode for notebook generation. Default: local",
    )
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG_PATH),
        help="Path to config JSON. Default: config/pdfs.json",
    )
    parser.add_argument(
        "--prompt",
        default=str(DEFAULT_PROMPT_PATH),
        help=(
            "Path to Gemini prompt markdown. "
            "Default: scripts/ai_clients/prompts/restore_math_text.md"
        ),
    )

    return parser.parse_args(argv)


def run_pipeline_for_theme(
    theme_name: str,
    mode: ConvertMode,
    config_path: Path,
    prompt_path: Path,
) -> None:
    """
    指定テーマについて、PDFテキスト化からNotebook生成までを一括実行する。

    処理:
    1. config/pdfs.json から指定テーマの設定を読み込む
    2. PDFをページ区切り付きテキストへ変換する
    3. OCR済みテキストをNotebookへ変換する
    4. mode が gemini の場合はGemini補正を挟む

    Args:
        theme_name:
            処理対象テーマ名。
        mode:
            Notebook生成モード。local または gemini。
        config_path:
            config/pdfs.json のパス。
        prompt_path:
            Geminiプロンプトファイルのパス。
    """
    from ocr_pdf_to_text import run_ocr_for_theme
    from text_to_notebook import run_text_to_notebook_for_theme

    project_root = get_project_root()

    log(f"[START] run_pipeline theme={theme_name} mode={mode}")
    log(f"[CONFIG] config_path={config_path}")
    log(f"[PROMPT] prompt_path={prompt_path}")

    theme_config = get_theme_config(
        config_path=config_path,
        theme_name=theme_name,
        project_root=project_root,
    )

    log("[PIPELINE] OCR start")
    run_ocr_for_theme(theme_config)
    log("[PIPELINE] OCR done")

    log("[PIPELINE] Notebook generation start")
    run_text_to_notebook_for_theme(
        theme_config=theme_config,
        mode=mode,
        prompt_path=prompt_path,
    )
    log("[PIPELINE] Notebook generation done")

    log(f"[DONE] run_pipeline theme={theme_name} mode={mode}")


def main(argv: Sequence[str] | None = None) -> None:
    """
    一括実行CLIのエントリーポイント。

    Args:
        argv:
            テスト用の任意引数。
            None の場合はコマンドライン引数を使用する。
    """
    args = parse_args(argv)

    try:
        project_root = get_project_root()
        config_path = project_root / args.config
        prompt_path = project_root / args.prompt

        run_pipeline_for_theme(
            theme_name=args.theme,
            mode=args.mode,
            config_path=config_path,
            prompt_path=prompt_path,
        )
    except KeyboardInterrupt:
        log("[INTERRUPTED] run_pipeline was stopped by Ctrl+C")
        raise SystemExit(130)


if __name__ == "__main__":
    main()