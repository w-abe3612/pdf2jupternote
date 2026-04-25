from __future__ import annotations

import argparse
import math
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from ai_clients.gemini_client import load_prompt
from utility.config_loader import get_theme_config
from utility.path_utils import get_project_root
from utility.text_utils import list_text_files, read_text, split_pages


DEFAULT_CONFIG_PATH = Path("config/pdfs.json")
DEFAULT_PROMPT_PATH = Path("scripts/ai_clients/prompts/restore_math_text.md")
DEFAULT_MODEL = "gemini-2.5-flash-lite"
DEFAULT_CHARS_PER_TOKEN = 1.5
DEFAULT_OUTPUT_TOKEN_RATIO = 0.8


# 概算用の単価。Gemini APIの価格は変わる可能性があるため、必要に応じて更新する。
MODEL_PRICING: dict[str, dict[str, float]] = {
    "gemini-2.5-flash-lite": {
        "input_price_per_1m": 0.10,
        "output_price_per_1m": 0.40,
    },
    "gemini-2.5-flash": {
        "input_price_per_1m": 0.30,
        "output_price_per_1m": 2.50,
    },
    "gemini-3-flash-preview": {
        "input_price_per_1m": 0.50,
        "output_price_per_1m": 3.00,
    },
}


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
        raise argparse.ArgumentTypeError("value must be a positive integer.") from e

    if parsed < 1:
        raise argparse.ArgumentTypeError("value must be greater than or equal to 1.")

    return parsed


def positive_float(value: str) -> float:
    """
    argparse用の正の小数バリデーション。

    Args:
        value:
            CLIから渡された文字列。

    Returns:
        float:
            0より大きい小数。

    Raises:
        argparse.ArgumentTypeError:
            0以下または小数でない場合。
    """
    try:
        parsed = float(value)
    except ValueError as e:
        raise argparse.ArgumentTypeError("value must be a positive number.") from e

    if parsed <= 0:
        raise argparse.ArgumentTypeError("value must be greater than 0.")

    return parsed


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """
    Gemini API利用料金を概算するCLI引数を解析する。

    このCLIはGemini APIへ通信しない。
    OCR済みテキストとプロンプト文字数から、入力トークン数・出力トークン数・料金を概算する。

    Args:
        argv:
            テスト時に任意の引数を渡すための引数。
            None の場合はコマンドライン引数を使用する。

    Returns:
        argparse.Namespace:
            theme, config, prompt, model などを含む引数オブジェクト。
    """
    parser = argparse.ArgumentParser(
        description="Estimate Gemini API cost from OCR text files without calling Gemini API."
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
    parser.add_argument(
        "--prompt",
        default=str(DEFAULT_PROMPT_PATH),
        help="Path to Gemini prompt markdown. Default: scripts/ai_clients/prompts/restore_math_text.md",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Gemini model name for pricing estimate. Default: {DEFAULT_MODEL}",
    )
    parser.add_argument(
        "--only-file",
        default=None,
        help=(
            "Estimate only the specified .txt file name in the theme text directory. "
            "Example: --only-file '10-3-2_画像認識①.txt'"
        ),
    )
    parser.add_argument(
        "--max-files",
        type=positive_int,
        default=None,
        help="Estimate only the first N text files after sorting. Example: --max-files 1",
    )
    parser.add_argument(
        "--start-page",
        type=positive_int,
        default=None,
        help="Estimate only pages whose page number is greater than or equal to this value.",
    )
    parser.add_argument(
        "--max-pages",
        type=positive_int,
        default=None,
        help="Estimate only the first N selected pages per file.",
    )
    parser.add_argument(
        "--chars-per-token",
        type=positive_float,
        default=DEFAULT_CHARS_PER_TOKEN,
        help=(
            "Rough conversion ratio from characters to tokens. "
            "Default: 1.5 means 1 token is roughly 1.5 characters."
        ),
    )
    parser.add_argument(
        "--output-token-ratio",
        type=positive_float,
        default=DEFAULT_OUTPUT_TOKEN_RATIO,
        help=(
            "Estimated output tokens ratio against input tokens. "
            "Default: 0.8"
        ),
    )
    parser.add_argument(
        "--input-price-per-1m",
        type=positive_float,
        default=None,
        help=(
            "USD price per 1M input tokens. "
            "Overrides model default price when specified."
        ),
    )
    parser.add_argument(
        "--output-price-per-1m",
        type=positive_float,
        default=None,
        help=(
            "USD price per 1M output tokens. "
            "Overrides model default price when specified."
        ),
    )

    return parser.parse_args(argv)


def build_request_text_for_estimate(prompt: str, page_text: str) -> str:
    """
    Geminiへ送る想定の文字列を概算用に作る。

    実際のGemini API通信は行わない。
    ai_clients.gemini_client.build_prompt_with_input() と同じ考え方で、
    プロンプト内に <<<OCR_TEXT>>> があれば置換し、なければ末尾にOCR本文を追加する。

    Args:
        prompt:
            Gemini用プロンプト。
        page_text:
            1ページ分のOCR済みテキスト。

    Returns:
        str:
            Geminiへ送る想定の文字列。
    """
    placeholder = "<<<OCR_TEXT>>>"

    if placeholder in prompt:
        return prompt.replace(placeholder, page_text)

    return f"{prompt.rstrip()}\n\n{page_text}"


def estimate_tokens_from_chars(char_count: int, chars_per_token: float) -> int:
    """
    文字数からトークン数を概算する。

    正確なトークン数ではなく、料金把握のための概算である。

    Args:
        char_count:
            文字数。
        chars_per_token:
            1 token あたりの概算文字数。

    Returns:
        int:
            推定トークン数。

    Raises:
        ValueError:
            chars_per_token が0以下の場合。
    """
    if chars_per_token <= 0:
        raise ValueError("chars_per_token must be greater than 0.")

    if char_count <= 0:
        return 0

    return math.ceil(char_count / chars_per_token)


def estimate_cost(
    input_tokens: int,
    output_tokens: int,
    input_price_per_1m: float,
    output_price_per_1m: float,
) -> dict[str, float]:
    """
    入力・出力トークン数からUSD料金を概算する。

    Args:
        input_tokens:
            推定入力トークン数。
        output_tokens:
            推定出力トークン数。
        input_price_per_1m:
            100万入力トークンあたりの価格USD。
        output_price_per_1m:
            100万出力トークンあたりの価格USD。

    Returns:
        dict[str, float]:
            入力料金、出力料金、合計料金。
    """
    input_cost = input_tokens / 1_000_000 * input_price_per_1m
    output_cost = output_tokens / 1_000_000 * output_price_per_1m
    total_cost = input_cost + output_cost

    return {
        "input_cost_usd": input_cost,
        "output_cost_usd": output_cost,
        "total_cost_usd": total_cost,
    }


def resolve_model_pricing(
    model: str,
    input_price_per_1m: float | None,
    output_price_per_1m: float | None,
) -> tuple[float, float]:
    """
    モデル名と任意の単価上書きから、見積もりに使う単価を決定する。

    既知モデルの場合:
    - コード内のデフォルト単価を使う
    - CLIで単価が指定された場合は、その値で上書きする

    未知モデルの場合:
    - input_price_per_1m と output_price_per_1m の両方を必須とする

    Args:
        model:
            Geminiモデル名。
        input_price_per_1m:
            100万入力トークンあたりの価格USD。
        output_price_per_1m:
            100万出力トークンあたりの価格USD。

    Returns:
        tuple[float, float]:
            入力単価、出力単価。

    Raises:
        ValueError:
            未知モデルで単価指定が不足している場合。
    """
    default_pricing = MODEL_PRICING.get(model)

    if default_pricing is None:
        if input_price_per_1m is None or output_price_per_1m is None:
            raise ValueError(
                f"Unknown model pricing: {model}. "
                "Please provide both --input-price-per-1m and --output-price-per-1m."
            )

        return input_price_per_1m, output_price_per_1m

    resolved_input_price = (
        input_price_per_1m
        if input_price_per_1m is not None
        else default_pricing["input_price_per_1m"]
    )
    resolved_output_price = (
        output_price_per_1m
        if output_price_per_1m is not None
        else default_pricing["output_price_per_1m"]
    )

    return resolved_input_price, resolved_output_price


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
            指定したファイル名だけを見積もる場合のファイル名。
        max_files:
            先頭から見積もる最大ファイル数。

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


def select_pages(
    pages: list[tuple[int, str]],
    start_page: int | None = None,
    max_pages: int | None = None,
) -> list[tuple[int, str]]:
    """
    CLIオプションに応じて見積もり対象ページを絞り込む。

    Args:
        pages:
            split_pages() で得られたページ番号と本文の一覧。
        start_page:
            指定ページ番号以降だけ見積もる。
        max_pages:
            見積もる最大ページ数。

    Returns:
        list[tuple[int, str]]:
            絞り込み後のページ一覧。

    Raises:
        ValueError:
            start_page または max_pages が1未満の場合。
    """
    selected_pages = pages

    if start_page is not None:
        if start_page < 1:
            raise ValueError("start_page must be greater than or equal to 1.")

        selected_pages = [
            (page_number, page_text)
            for page_number, page_text in selected_pages
            if page_number >= start_page
        ]

    if max_pages is not None:
        if max_pages < 1:
            raise ValueError("max_pages must be greater than or equal to 1.")

        selected_pages = selected_pages[:max_pages]

    return selected_pages


def estimate_file_cost(
    text_path: Path,
    prompt: str,
    chars_per_token: float,
    output_token_ratio: float,
    input_price_per_1m: float,
    output_price_per_1m: float,
    start_page: int | None = None,
    max_pages: int | None = None,
) -> dict[str, Any]:
    """
    1つのOCR済みテキストファイルについて、Gemini API料金を概算する。

    Gemini API通信は行わない。
    実際にGeminiへ送る想定の「プロンプト + ページ本文」文字数から入力トークンを概算する。

    Args:
        text_path:
            OCR済みテキストファイルのパス。
        prompt:
            Gemini用プロンプト本文。
        chars_per_token:
            文字数からトークン数へ変換する概算係数。
        output_token_ratio:
            入力トークン数に対する出力トークン数の概算比率。
        input_price_per_1m:
            100万入力トークンあたりの価格USD。
        output_price_per_1m:
            100万出力トークンあたりの価格USD。
        start_page:
            指定ページ番号以降だけ見積もる。
        max_pages:
            見積もる最大ページ数。

    Returns:
        dict[str, Any]:
            ファイル単位の概算結果。
    """
    text = read_text(text_path)
    pages = split_pages(text)
    selected_pages = select_pages(
        pages=pages,
        start_page=start_page,
        max_pages=max_pages,
    )

    prompt_chars_per_page = len(prompt)
    content_chars = sum(len(page_text) for _, page_text in selected_pages)

    request_texts = [
        build_request_text_for_estimate(prompt=prompt, page_text=page_text)
        for _, page_text in selected_pages
    ]
    input_chars = sum(len(request_text) for request_text in request_texts)

    estimated_input_tokens = estimate_tokens_from_chars(
        char_count=input_chars,
        chars_per_token=chars_per_token,
    )
    estimated_output_tokens = math.ceil(estimated_input_tokens * output_token_ratio)

    cost = estimate_cost(
        input_tokens=estimated_input_tokens,
        output_tokens=estimated_output_tokens,
        input_price_per_1m=input_price_per_1m,
        output_price_per_1m=output_price_per_1m,
    )

    return {
        "file_name": text_path.name,
        "text_path": text_path,
        "pages": len(selected_pages),
        "selected_page_numbers": [page_number for page_number, _ in selected_pages],
        "content_chars": content_chars,
        "input_chars": input_chars,
        "prompt_chars_per_page": prompt_chars_per_page,
        "estimated_input_tokens": estimated_input_tokens,
        "estimated_output_tokens": estimated_output_tokens,
        "estimated_input_cost_usd": cost["input_cost_usd"],
        "estimated_output_cost_usd": cost["output_cost_usd"],
        "estimated_total_cost_usd": cost["total_cost_usd"],
    }


def format_usd(value: float) -> str:
    """
    USD料金を表示用に整形する。

    Args:
        value:
            USD金額。

    Returns:
        str:
            表示用文字列。
    """
    return f"${value:.4f}" if value < 0.01 else f"${value:.2f}"


def run_estimate_for_theme(
    theme_name: str,
    config_path: Path,
    prompt_path: Path,
    model: str,
    only_file: str | None = None,
    max_files: int | None = None,
    start_page: int | None = None,
    max_pages: int | None = None,
    chars_per_token: float = DEFAULT_CHARS_PER_TOKEN,
    output_token_ratio: float = DEFAULT_OUTPUT_TOKEN_RATIO,
    input_price_per_1m: float | None = None,
    output_price_per_1m: float | None = None,
) -> None:
    """
    指定テーマについて、Gemini API利用料金を概算して表示する。

    この関数はGemini APIへ通信しない。
    出力される料金は正確な請求額ではなく、OCR済みテキストの文字数から計算した概算である。

    Args:
        theme_name:
            config/pdfs.json に定義されたテーマ名。
        config_path:
            config/pdfs.json のパス。
        prompt_path:
            Geminiプロンプトファイルのパス。
        model:
            料金見積もりに使うモデル名。
        only_file:
            指定した .txt ファイルのみ見積もる場合のファイル名。
        max_files:
            先頭から見積もる最大ファイル数。
        start_page:
            指定ページ番号以降だけ見積もる。
        max_pages:
            見積もる最大ページ数。
        chars_per_token:
            1 token あたりの概算文字数。
        output_token_ratio:
            入力トークン数に対する出力トークン数の概算比率。
        input_price_per_1m:
            100万入力トークンあたりの価格USD。
        output_price_per_1m:
            100万出力トークンあたりの価格USD。
    """
    project_root = get_project_root()

    theme_config = get_theme_config(
        config_path=config_path,
        theme_name=theme_name,
        project_root=project_root,
    )
    prompt = load_prompt(prompt_path)

    resolved_input_price, resolved_output_price = resolve_model_pricing(
        model=model,
        input_price_per_1m=input_price_per_1m,
        output_price_per_1m=output_price_per_1m,
    )

    all_text_files = list_text_files(theme_config.text_dir)
    selected_text_files = select_text_files(
        text_files=all_text_files,
        only_file=only_file,
        max_files=max_files,
    )

    log(f"[START] estimate_gemini_cost theme={theme_name}")
    log("[NOTE] This is a rough estimate. No Gemini API request will be sent.")
    log(f"[MODEL] {model}")
    log(
        "[PRICE] "
        f"input=${resolved_input_price:.2f} / 1M tokens, "
        f"output=${resolved_output_price:.2f} / 1M tokens"
    )
    log(f"[INPUT] text_dir={theme_config.text_dir}")
    log(f"[FILES] all={len(all_text_files)} selected={len(selected_text_files)}")

    if only_file:
        log(f"[FILTER] only_file={Path(only_file).name}")

    if max_files is not None:
        log(f"[FILTER] max_files={max_files}")

    if start_page is not None:
        log(f"[FILTER] start_page={start_page}")

    if max_pages is not None:
        log(f"[FILTER] max_pages={max_pages}")

    file_results = [
        estimate_file_cost(
            text_path=text_path,
            prompt=prompt,
            chars_per_token=chars_per_token,
            output_token_ratio=output_token_ratio,
            input_price_per_1m=resolved_input_price,
            output_price_per_1m=resolved_output_price,
            start_page=start_page,
            max_pages=max_pages,
        )
        for text_path in selected_text_files
    ]

    total_pages = sum(result["pages"] for result in file_results)
    total_content_chars = sum(result["content_chars"] for result in file_results)
    total_input_chars = sum(result["input_chars"] for result in file_results)
    total_input_tokens = sum(result["estimated_input_tokens"] for result in file_results)
    total_output_tokens = sum(result["estimated_output_tokens"] for result in file_results)
    total_input_cost = sum(result["estimated_input_cost_usd"] for result in file_results)
    total_output_cost = sum(result["estimated_output_cost_usd"] for result in file_results)
    total_cost = sum(result["estimated_total_cost_usd"] for result in file_results)

    log(f"[PAGES] selected={total_pages}")
    log(f"[ESTIMATE] content_chars={total_content_chars}")
    log(f"[ESTIMATE] input_chars={total_input_chars}")
    log(f"[ESTIMATE] prompt_chars_per_page={len(prompt)}")
    log(f"[ESTIMATE] chars_per_token={chars_per_token}")
    log(f"[ESTIMATE] output_token_ratio={output_token_ratio}")
    log(f"[ESTIMATE] estimated_input_tokens={total_input_tokens}")
    log(f"[ESTIMATE] estimated_output_tokens={total_output_tokens}")
    log(f"[ESTIMATE] estimated_input_cost_usd={format_usd(total_input_cost)}")
    log(f"[ESTIMATE] estimated_output_cost_usd={format_usd(total_output_cost)}")
    log(f"[ESTIMATE] estimated_total_cost_usd={format_usd(total_cost)}")

    log("")
    log("[DETAIL]")

    for index, result in enumerate(file_results, start=1):
        log(f"{index}. {result['file_name']}")
        log(f"   pages={result['pages']}")
        log(f"   content_chars={result['content_chars']}")
        log(f"   input_chars={result['input_chars']}")
        log(f"   estimated_input_tokens={result['estimated_input_tokens']}")
        log(f"   estimated_output_tokens={result['estimated_output_tokens']}")
        log(
            "   estimated_total_cost_usd="
            f"{format_usd(result['estimated_total_cost_usd'])}"
        )

    log("")
    log("[DONE] estimate_gemini_cost")


def main(argv: Sequence[str] | None = None) -> None:
    """
    Gemini API料金概算CLIのエントリーポイント。

    Args:
        argv:
            テスト用の任意引数。
            None の場合はコマンドライン引数を使用する。
    """
    args = parse_args(argv)

    try:
        project_root = get_project_root()

        config_path = Path(args.config)
        if not config_path.is_absolute():
            config_path = project_root / config_path

        prompt_path = Path(args.prompt)
        if not prompt_path.is_absolute():
            prompt_path = project_root / prompt_path

        run_estimate_for_theme(
            theme_name=args.theme,
            config_path=config_path,
            prompt_path=prompt_path,
            model=args.model,
            only_file=args.only_file,
            max_files=args.max_files,
            start_page=args.start_page,
            max_pages=args.max_pages,
            chars_per_token=args.chars_per_token,
            output_token_ratio=args.output_token_ratio,
            input_price_per_1m=args.input_price_per_1m,
            output_price_per_1m=args.output_price_per_1m,
        )
    except Exception as e:
        log(f"[ERROR] {e}")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()