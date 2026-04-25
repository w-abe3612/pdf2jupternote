from __future__ import annotations

from pathlib import Path


class PdfProcessingError(Exception):
    """
    PDF処理中に問題が発生した場合の例外。
    """


def list_pdf_files(pdf_dir: Path) -> list[Path]:
    """
    PDF入力フォルダから .pdf ファイル一覧を取得する。

    想定:
    - 拡張子 .pdf のみ対象にする
    - ファイル名順にソートする
    - PDFが存在しない場合はエラーにする

    Args:
        pdf_dir:
            PDF入力フォルダ。

    Returns:
        list[Path]:
            PDFファイル一覧。

    Raises:
        PdfProcessingError:
            PDFフォルダが存在しない、PDFが1件も存在しないなどの場合。
    """
    if not pdf_dir.exists():
        raise PdfProcessingError(f"PDF directory does not exist: {pdf_dir}")

    if not pdf_dir.is_dir():
        raise PdfProcessingError(f"PDF path is not a directory: {pdf_dir}")

    pdf_files = sorted(
        (path for path in pdf_dir.iterdir() if path.is_file() and path.suffix.lower() == ".pdf"),
        key=lambda path: path.name.lower(),
    )

    if not pdf_files:
        raise PdfProcessingError(f"No PDF files found in: {pdf_dir}")

    return pdf_files


def extract_text_by_page(pdf_path: Path) -> list[str]:
    """
    PDFからページ単位でテキストを抽出する。

    初期実装では、テキスト抽出可能なPDFを主対象とする。
    画像PDFに対する本格OCRは後続フェーズで扱う。

    Args:
        pdf_path:
            入力PDFファイル。

    Returns:
        list[str]:
            ページごとの抽出テキスト。

    Raises:
        PdfProcessingError:
            PDF読み込みに失敗した場合。
    """
    if not pdf_path.exists():
        raise PdfProcessingError(f"PDF file does not exist: {pdf_path}")

    if not pdf_path.is_file():
        raise PdfProcessingError(f"PDF path is not a file: {pdf_path}")

    try:
        from pypdf import PdfReader
    except ImportError as e:
        raise PdfProcessingError(
            "pypdf is required to extract text from PDF files. "
            "Install it with: pip install pypdf"
        ) from e

    try:
        reader = PdfReader(str(pdf_path))
    except Exception as e:
        raise PdfProcessingError(f"Failed to read PDF file: {pdf_path}") from e

    pages: list[str] = []

    for page_index, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
            pages.append(text.strip())
        except Exception as e:
            pages.append(f"[ERROR] Failed to extract text from page {page_index}: {e}")

    if not pages:
        raise PdfProcessingError(f"No pages found in PDF file: {pdf_path}")

    return pages


def build_page_separated_text(pages: list[str]) -> str:
    """
    ページごとのテキストから、ページ区切り付きテキストを作る。

    形式:
        ===== PAGE 1 =====
        本文...

        ===== PAGE 2 =====
        本文...

    Args:
        pages:
            ページごとの本文。

    Returns:
        str:
            ページ区切り付きテキスト。
    """
    sections: list[str] = []

    for index, page_text in enumerate(pages, start=1):
        sections.append(f"===== PAGE {index} =====\n{page_text.strip()}")

    return "\n\n".join(sections).rstrip() + "\n"


def save_text(text: str, output_path: Path) -> None:
    """
    テキストをUTF-8で保存する。

    Args:
        text:
            保存するテキスト。
        output_path:
            出力ファイルパス。
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(text, encoding="utf-8")