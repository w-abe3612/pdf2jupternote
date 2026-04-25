from __future__ import annotations

import argparse
import math
from pathlib import Path

import pytest

import estimate_gemini_cost


def test_positive_int_accepts_positive_integer() -> None:
    assert estimate_gemini_cost.positive_int("1") == 1
    assert estimate_gemini_cost.positive_int("10") == 10


def test_positive_int_rejects_zero_and_negative() -> None:
    with pytest.raises(argparse.ArgumentTypeError):
        estimate_gemini_cost.positive_int("0")

    with pytest.raises(argparse.ArgumentTypeError):
        estimate_gemini_cost.positive_int("-1")


def test_positive_float_accepts_positive_number() -> None:
    assert estimate_gemini_cost.positive_float("1.5") == 1.5
    assert estimate_gemini_cost.positive_float("0.1") == 0.1


def test_positive_float_rejects_zero_and_negative() -> None:
    with pytest.raises(argparse.ArgumentTypeError):
        estimate_gemini_cost.positive_float("0")

    with pytest.raises(argparse.ArgumentTypeError):
        estimate_gemini_cost.positive_float("-0.1")


def test_estimate_tokens_from_chars_returns_ceil_value() -> None:
    assert estimate_gemini_cost.estimate_tokens_from_chars(
        char_count=10,
        chars_per_token=1.5,
    ) == 7


def test_estimate_tokens_from_chars_returns_zero_for_empty_chars() -> None:
    assert estimate_gemini_cost.estimate_tokens_from_chars(
        char_count=0,
        chars_per_token=1.5,
    ) == 0


def test_estimate_tokens_from_chars_rejects_invalid_ratio() -> None:
    with pytest.raises(ValueError):
        estimate_gemini_cost.estimate_tokens_from_chars(
            char_count=10,
            chars_per_token=0,
        )


def test_estimate_cost_returns_input_output_and_total_cost() -> None:
    result = estimate_gemini_cost.estimate_cost(
        input_tokens=1_000_000,
        output_tokens=500_000,
        input_price_per_1m=0.10,
        output_price_per_1m=0.40,
    )

    assert result["input_cost_usd"] == pytest.approx(0.10)
    assert result["output_cost_usd"] == pytest.approx(0.20)
    assert result["total_cost_usd"] == pytest.approx(0.30)


def test_resolve_model_pricing_returns_known_model_default() -> None:
    input_price, output_price = estimate_gemini_cost.resolve_model_pricing(
        model="gemini-2.5-flash-lite",
        input_price_per_1m=None,
        output_price_per_1m=None,
    )

    assert input_price == pytest.approx(0.10)
    assert output_price == pytest.approx(0.40)


def test_resolve_model_pricing_allows_known_model_override() -> None:
    input_price, output_price = estimate_gemini_cost.resolve_model_pricing(
        model="gemini-2.5-flash-lite",
        input_price_per_1m=0.20,
        output_price_per_1m=0.80,
    )

    assert input_price == pytest.approx(0.20)
    assert output_price == pytest.approx(0.80)


def test_resolve_model_pricing_accepts_unknown_model_when_prices_are_given() -> None:
    input_price, output_price = estimate_gemini_cost.resolve_model_pricing(
        model="custom-model",
        input_price_per_1m=1.0,
        output_price_per_1m=2.0,
    )

    assert input_price == pytest.approx(1.0)
    assert output_price == pytest.approx(2.0)


def test_resolve_model_pricing_raises_for_unknown_model_without_prices() -> None:
    with pytest.raises(ValueError):
        estimate_gemini_cost.resolve_model_pricing(
            model="custom-model",
            input_price_per_1m=None,
            output_price_per_1m=None,
        )


def test_select_text_files_returns_all_when_no_filter(tmp_path: Path) -> None:
    text_files = [
        tmp_path / "a.txt",
        tmp_path / "b.txt",
    ]

    selected = estimate_gemini_cost.select_text_files(text_files)

    assert selected == text_files


def test_select_text_files_filters_by_only_file(tmp_path: Path) -> None:
    text_files = [
        tmp_path / "a.txt",
        tmp_path / "b.txt",
    ]

    selected = estimate_gemini_cost.select_text_files(
        text_files=text_files,
        only_file="b.txt",
    )

    assert selected == [tmp_path / "b.txt"]


def test_select_text_files_accepts_path_like_only_file(tmp_path: Path) -> None:
    text_files = [
        tmp_path / "a.txt",
        tmp_path / "b.txt",
    ]

    selected = estimate_gemini_cost.select_text_files(
        text_files=text_files,
        only_file="data/sample_theme/text/b.txt",
    )

    assert selected == [tmp_path / "b.txt"]


def test_select_text_files_raises_when_only_file_is_missing(tmp_path: Path) -> None:
    text_files = [
        tmp_path / "a.txt",
        tmp_path / "b.txt",
    ]

    with pytest.raises(FileNotFoundError):
        estimate_gemini_cost.select_text_files(
            text_files=text_files,
            only_file="missing.txt",
        )


def test_select_text_files_filters_by_max_files(tmp_path: Path) -> None:
    text_files = [
        tmp_path / "a.txt",
        tmp_path / "b.txt",
        tmp_path / "c.txt",
    ]

    selected = estimate_gemini_cost.select_text_files(
        text_files=text_files,
        max_files=2,
    )

    assert selected == [
        tmp_path / "a.txt",
        tmp_path / "b.txt",
    ]


def test_select_pages_returns_all_when_no_filter() -> None:
    pages = [
        (1, "page1"),
        (2, "page2"),
    ]

    selected = estimate_gemini_cost.select_pages(pages)

    assert selected == pages


def test_select_pages_filters_by_start_page() -> None:
    pages = [
        (1, "page1"),
        (2, "page2"),
        (3, "page3"),
    ]

    selected = estimate_gemini_cost.select_pages(
        pages=pages,
        start_page=2,
    )

    assert selected == [
        (2, "page2"),
        (3, "page3"),
    ]


def test_select_pages_filters_by_max_pages() -> None:
    pages = [
        (1, "page1"),
        (2, "page2"),
        (3, "page3"),
    ]

    selected = estimate_gemini_cost.select_pages(
        pages=pages,
        max_pages=2,
    )

    assert selected == [
        (1, "page1"),
        (2, "page2"),
    ]


def test_select_pages_applies_start_page_then_max_pages() -> None:
    pages = [
        (1, "page1"),
        (2, "page2"),
        (3, "page3"),
        (4, "page4"),
    ]

    selected = estimate_gemini_cost.select_pages(
        pages=pages,
        start_page=2,
        max_pages=2,
    )

    assert selected == [
        (2, "page2"),
        (3, "page3"),
    ]


def test_estimate_file_cost_returns_file_estimate(tmp_path: Path) -> None:
    text_path = tmp_path / "sample.txt"
    text_path.write_text(
        """===== PAGE 1 =====
abc

===== PAGE 2 =====
de
""",
        encoding="utf-8",
    )

    prompt = "prompt"

    result = estimate_gemini_cost.estimate_file_cost(
        text_path=text_path,
        prompt=prompt,
        chars_per_token=2.0,
        output_token_ratio=0.5,
        input_price_per_1m=1.0,
        output_price_per_1m=2.0,
    )

    expected_input_chars = len("prompt\n\nabc") + len("prompt\n\nde")
    expected_input_tokens = math.ceil(expected_input_chars / 2.0)
    expected_output_tokens = math.ceil(expected_input_tokens * 0.5)

    assert result["file_name"] == "sample.txt"
    assert result["pages"] == 2
    assert result["selected_page_numbers"] == [1, 2]
    assert result["content_chars"] == 5
    assert result["input_chars"] == expected_input_chars
    assert result["prompt_chars_per_page"] == len(prompt)
    assert result["estimated_input_tokens"] == expected_input_tokens
    assert result["estimated_output_tokens"] == expected_output_tokens
    assert result["estimated_total_cost_usd"] == pytest.approx(
        expected_input_tokens / 1_000_000 * 1.0
        + expected_output_tokens / 1_000_000 * 2.0
    )


def test_estimate_file_cost_applies_page_filters(tmp_path: Path) -> None:
    text_path = tmp_path / "sample.txt"
    text_path.write_text(
        """===== PAGE 1 =====
aaa

===== PAGE 2 =====
bbb

===== PAGE 3 =====
ccc
""",
        encoding="utf-8",
    )

    result = estimate_gemini_cost.estimate_file_cost(
        text_path=text_path,
        prompt="prompt",
        chars_per_token=1.5,
        output_token_ratio=0.8,
        input_price_per_1m=0.10,
        output_price_per_1m=0.40,
        start_page=2,
        max_pages=1,
    )

    assert result["pages"] == 1
    assert result["selected_page_numbers"] == [2]
    assert result["content_chars"] == len("bbb")


def test_estimate_file_cost_does_not_require_gemini_api_key(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    text_path = tmp_path / "sample.txt"
    text_path.write_text(
        """===== PAGE 1 =====
本文
""",
        encoding="utf-8",
    )

    result = estimate_gemini_cost.estimate_file_cost(
        text_path=text_path,
        prompt="prompt",
        chars_per_token=1.5,
        output_token_ratio=0.8,
        input_price_per_1m=0.10,
        output_price_per_1m=0.40,
    )

    assert result["pages"] == 1
    assert result["estimated_input_tokens"] > 0


def test_parse_args_accepts_main_options() -> None:
    args = estimate_gemini_cost.parse_args(
        [
            "--theme",
            "udemyai_course",
            "--model",
            "gemini-2.5-flash-lite",
            "--only-file",
            "10-3-2_画像認識①.txt",
            "--max-files",
            "1",
            "--start-page",
            "2",
            "--max-pages",
            "3",
            "--chars-per-token",
            "1.5",
            "--output-token-ratio",
            "0.8",
            "--input-price-per-1m",
            "0.10",
            "--output-price-per-1m",
            "0.40",
        ]
    )

    assert args.theme == "udemyai_course"
    assert args.model == "gemini-2.5-flash-lite"
    assert args.only_file == "10-3-2_画像認識①.txt"
    assert args.max_files == 1
    assert args.start_page == 2
    assert args.max_pages == 3
    assert args.chars_per_token == pytest.approx(1.5)
    assert args.output_token_ratio == pytest.approx(0.8)
    assert args.input_price_per_1m == pytest.approx(0.10)
    assert args.output_price_per_1m == pytest.approx(0.40)