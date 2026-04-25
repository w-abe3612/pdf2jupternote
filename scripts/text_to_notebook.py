from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from ai_clients.gemini_client import (
    GeminiClient,
    GeminiClientError,
    load_gemini_api_key,
    load_prompt,
)
from utility.config_loader import ThemeConfig, get_theme_config
from utility.notebook_utils import (
    build_markdown_cell,
    build_metadata_cell,
    build_notebook,
    save_notebook,
)
from utility.path_utils import build_output_path, get_project_root
from utility.text_utils import is_empty_text, list_text_files, read_text, split_pages


DEFAULT_CONFIG_PATH = Path("config/pdfs.json")
DEFAULT_PROMPT_PATH = Path("scripts/ai_clients/prompts/restore_math_text.md")
ConvertMode = Literal["local", "gemini"]


def log(message: str) -> None:
    """
    CLI実行時の進捗を即時表示する。

    Docker実行時でも進捗が見えるように flush=True を使う。
    """
    print(message, flush=True)


def positive_int(value: str) -> int:
    """
    argparse用の正の整数バリデーション。

    Args:
        value:
            CLIから渡された文字列。

    Returns:
        int:
            1以上の整数。

    Raises:
        argparse.ArgumentTypeError:
            1未満または整数でない場合。
    """
    try:
        parsed = int(value)
    except ValueError as e:
        raise argparse.ArgumentTypeError("--max-files must be a positive integer.") from e

    if parsed < 1:
        raise argparse.ArgumentTypeError("--max-files must be greater than or equal to 1.")

    return parsed


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """
    OCR済みテキストをNotebook化するCLI引数を解析する。

    Args:
        argv:
            テスト時に任意の引数を渡すための引数。
            None の場合はコマンドライン引数を使用する。

    Returns:
        argparse.Namespace:
            theme, mode, config, prompt, only_file, max_files を含む引数オブジェクト。
    """
    parser = argparse.ArgumentParser(
        description="Convert OCR text files to Jupyter Notebook files."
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
        help="Conversion mode. Default: local",
    )
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG_PATH),
        help="Path to config JSON. Default: config/pdfs.json",
    )
    parser.add_argument(
        "--prompt",
        default=str(DEFAULT_PROMPT_PATH),
        help="Path to Gemini prompt markdown. Default: scripts/ai_clients/prompts/restore_math_text.md",
    )
    parser.add_argument(
        "--only-file",
        default=None,
        help=(
            "Process only the specified .txt file name in the theme text directory. "
            "Example: --only-file '10-3-2_画像認識①.txt'"
        ),
    )
    parser.add_argument(
        "--max-files",
        type=positive_int,
        default=None,
        help="Process only the first N text files after sorting. Example: --max-files 1",
    )

    return parser.parse_args(argv)


def select_text_files(
    text_files: list[Path],
    only_file: str | None = None,
    max_files: int | None = None,
) -> list[Path]:
    """
    CLIオプションに応じて処理対象のテキストファイルを絞り込む。

    Args:
        text_files:
            text_dir から取得したテキストファイル一覧。
        only_file:
            指定したファイル名だけを処理する場合のファイル名。
        max_files:
            先頭から処理する最大ファイル数。

    Returns:
        list[Path]:
            絞り込み後のテキストファイル一覧。

    Raises:
        FileNotFoundError:
            only_file に一致するファイルがない場合。
        ValueError:
            max_files が1未満の場合。
    """
    selected_files = text_files

    if only_file:
        only_file_name = Path(only_file).name
        selected_files = [path for path in selected_files if path.name == only_file_name]

        if not selected_files:
            available = ", ".join(path.name for path in text_files[:10])
            raise FileNotFoundError(
                f"Specified --only-file was not found: {only_file_name}. "
                f"Available examples: {available}"
            )

    if max_files is not None:
        if max_files < 1:
            raise ValueError("max_files must be greater than or equal to 1.")

        selected_files = selected_files[:max_files]

    return selected_files


def convert_text_to_markdown_cells_local(text: str) -> list[dict]:
    """
    OCR済みテキストをlocalモードでMarkdownセルへ変換する。

    localモードではGeminiを使わず、ページ区切りごとの本文をそのまま
    Markdownセルに変換する。

    Args:
        text:
            OCR済みまたは抽出済みテキスト。

    Returns:
        list[dict]:
            Notebookに追加するMarkdownセル一覧。
    """
    pages = split_pages(text)
    total_pages = len(pages)

    log(f"[PAGES] local mode pages={total_pages}")

    cells: list[dict] = []

    for index, (page_number, page_text) in enumerate(pages, start=1):
        log(f"[PAGE] {index}/{total_pages} page={page_number} local convert")
        cells.append(build_markdown_cell(page_text))

    return cells


def convert_text_to_markdown_cells_gemini(
    text: str,
    gemini_client: GeminiClient,
    prompt: str,
) -> list[dict]:
    """
    OCR済みテキストをgeminiモードでMarkdownセルへ変換する。

    geminiモードでは、ページ単位でGeminiへ補正依頼し、
    返却されたMarkdown本文をNotebookセルに変換する。

    Args:
        text:
            OCR済みまたは抽出済みテキスト。
        gemini_client:
            Gemini APIクライアント。
        prompt:
            Geminiへ渡すプロンプト本文。

    Returns:
        list[dict]:
            Notebookに追加するMarkdownセル一覧。
    """
    pages = split_pages(text)
    total_pages = len(pages)
    cells: list[dict] = []

    log(f"[PAGES] gemini mode pages={total_pages}")

    for index, (page_number, page_text) in enumerate(pages, start=1):
        log(f"[GEMINI] {index}/{total_pages} page={page_number} sending to Gemini...")

        try:
            restored_text = gemini_client.restore_math_text(
                prompt=prompt,
                text=page_text,
            )
        except GeminiClientError:
            log(f"[ERROR] Gemini failed at page={page_number} ({index}/{total_pages})")
            raise

        log(f"[GEMINI] {index}/{total_pages} page={page_number} done")

        cells.append(build_markdown_cell(restored_text))

    return cells


def convert_text_file_to_notebook(
    text_path: Path,
    output_path: Path,
    theme_name: str,
    mode: ConvertMode,
    gemini_client: GeminiClient | None = None,
    prompt: str | None = None,
) -> None:
    """
    1つのOCR済みテキストファイルをNotebookファイルへ変換する。

    Args:
        text_path:
            入力テキストファイルのパス。
        output_path:
            出力Notebookファイルのパス。
        theme_name:
            テーマ名。
        mode:
            変換モード。local または gemini。
        gemini_client:
            geminiモードで使用するGeminiクライアント。
        prompt:
            geminiモードで使用するプロンプト本文。
    """
    log(f"[FILE] start: {text_path}")

    text = read_text(text_path)

    if is_empty_text(text):
        log(f"[SKIP] empty text: {text_path}")
        return

    pages = split_pages(text)
    log(f"[FILE] pages={len(pages)} source={text_path.name}")

    metadata_cell = build_metadata_cell(
        theme_name=theme_name,
        source_name=text_path.name,
        mode=mode,
        gemini_used=mode == "gemini",
    )

    if mode == "local":
        body_cells = convert_text_to_markdown_cells_local(text)
    elif mode == "gemini":
        if gemini_client is None:
            raise ValueError("gemini_client is required when mode is 'gemini'.")

        if prompt is None:
            raise ValueError("prompt is required when mode is 'gemini'.")

        body_cells = convert_text_to_markdown_cells_gemini(
            text=text,
            gemini_client=gemini_client,
            prompt=prompt,
        )
    else:
        raise ValueError(f"Unsupported mode: {mode}")

    notebook = build_notebook([metadata_cell, *body_cells])
    save_notebook(notebook, output_path)

    log(f"[SAVE] notebook saved: {output_path}")


def run_text_to_notebook_for_theme(
    theme_config: ThemeConfig,
    mode: ConvertMode,
    prompt_path: Path | None = None,
    only_file: str | None = None,
    max_files: int | None = None,
) -> None:
    """
    指定テーマ内のOCR済みテキストをNotebook化する。

    Args:
        theme_config:
            config/pdfs.json から取得したテーマ設定。
        mode:
            変換モード。local または gemini。
        prompt_path:
            geminiモードで使用するプロンプトファイルのパス。
        only_file:
            指定した .txt ファイルのみ処理する場合のファイル名。
        max_files:
            先頭から処理する最大ファイル数。
    """
    log(f"[START] text_to_notebook theme={theme_config.name} mode={mode}")
    log(f"[INPUT] text_dir={theme_config.text_dir}")
    log(f"[OUTPUT] notebook_dir={theme_config.notebook_dir}")

    all_text_files = list_text_files(theme_config.text_dir)
    text_files = select_text_files(
        text_files=all_text_files,
        only_file=only_file,
        max_files=max_files,
    )

    total_all_files = len(all_text_files)
    total_selected_files = len(text_files)

    log(f"[FILES] text files={total_all_files}")
    log(f"[FILES] selected files={total_selected_files}")

    if only_file:
        log(f"[FILTER] only_file={Path(only_file).name}")

    if max_files is not None:
        log(f"[FILTER] max_files={max_files}")

    gemini_client: GeminiClient | None = None
    prompt: str | None = None

    if mode == "gemini":
        if prompt_path is None:
            raise ValueError("prompt_path is required when mode is 'gemini'.")

        log(f"[GEMINI] loading prompt: {prompt_path}")
        api_key = load_gemini_api_key()
        prompt = load_prompt(prompt_path)
        gemini_client = GeminiClient(api_key)
        log("[GEMINI] client initialized")

    for index, text_path in enumerate(text_files, start=1):
        output_path = build_output_path(
            input_path=text_path,
            output_dir=theme_config.notebook_dir,
            suffix=".ipynb",
        )

        log(f"[FILE] {index}/{total_selected_files} processing: {text_path.name}")

        convert_text_file_to_notebook(
            text_path=text_path,
            output_path=output_path,
            theme_name=theme_config.name,
            mode=mode,
            gemini_client=gemini_client,
            prompt=prompt,
        )

    log(f"[DONE] text_to_notebook theme={theme_config.name} mode={mode}")


def main(argv: Sequence[str] | None = None) -> None:
    """
    Notebook生成CLIのエントリーポイント。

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

        log(f"[START] command=text_to_notebook theme={args.theme} mode={args.mode}")

        theme_config = get_theme_config(
            config_path=config_path,
            theme_name=args.theme,
            project_root=project_root,
        )

        run_text_to_notebook_for_theme(
            theme_config=theme_config,
            mode=args.mode,
            prompt_path=prompt_path,
            only_file=args.only_file,
            max_files=args.max_files,
        )

        log("[DONE] command=text_to_notebook")
    except GeminiClientError as e:
        log(f"[ERROR] {e}")
        raise SystemExit(1) from None
    except KeyboardInterrupt:
        log("[INTERRUPTED] text_to_notebook was stopped by Ctrl+C")
        raise SystemExit(130)


if __name__ == "__main__":
    main()