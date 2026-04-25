# pdf2jupternote 実装計画

## 1. 実装方針

pdf2jupternote は、以下の順序で実装する。

1. 仕様書を作る
2. 空関数で構成されたソースコードを作る
3. 空実装に対する単体テストを作る
4. テストが通るように実装する
5. Docker環境を整える
6. README.md に実行コマンドを整理する

本ファイルでは、次の段階で作成するソースコードとテストの単位を明確にする。

## 2. 実装ステップ全体

### Step 1: dump_all_files.py 作成

完了済み。

目的は、現在のプロジェクト全体をChatGPTへ渡しやすいテキストファイルとして出力すること。

### Step 2: docs仕様作成

本ステップ。

以下のファイルを作成する。

```text
docs/01_overview.md
docs/02_specification.md
docs/03_implementation_plan.md
```

### Step 3: 空関数のソースコード作成

仕様をもとに、実処理をまだ書かず、関数定義・引数・戻り値・docstringを先に作る。

### Step 4: 空実装に対する単体テスト作成

Step 3で作成した関数を対象に、pytestのテストファイルを作成する。

### Step 5: 実装

テストが通るように実装する。

### Step 6: Docker整備

Dockerfile、docker-compose.yml、requirements.txt を整える。

### Step 7: README.md整理

仕様ではなく、実行コマンド中心のチートシートとしてREADME.mdを整理する。

## 3. 次に作成するソースコード構成

次の段階では、以下のファイルを作成する。

```text
scripts/
  ocr_pdf_to_text.py
  text_to_notebook.py
  run_pipeline.py
  ai_clients/
    gemini_client.py
    prompts/
      restore_math_text.md
  utility/
    config_loader.py
    path_utils.py
    pdf_utils.py
    notebook_utils.py
    text_utils.py
```

## 4. 各ファイルの責務

## 4.1 scripts/ocr_pdf_to_text.py

PDFからテキストファイルを生成するCLIスクリプト。

責務：

- CLI引数 `--theme` を受け取る
- `config/pdfs.json` からテーマ設定を読み込む
- 指定テーマの `pdf_dir` からPDF一覧を取得する
- PDFごとにテキスト化する
- `text_dir` に `.txt` を保存する

想定する主要関数：

```python
def parse_args() -> argparse.Namespace:
    pass

def main() -> None:
    pass
```

## 4.2 scripts/text_to_notebook.py

OCR済みテキストからNotebookを生成するCLIスクリプト。

責務：

- CLI引数 `--theme` と `--mode` を受け取る
- `mode` は `local` または `gemini` とする
- `text_dir` から `.txt` ファイル一覧を取得する
- localモードではそのままNotebook化する
- geminiモードではGeminiで補正してからNotebook化する
- `notebook_dir` に `.ipynb` を保存する

想定する主要関数：

```python
def parse_args() -> argparse.Namespace:
    pass

def main() -> None:
    pass
```

## 4.3 scripts/run_pipeline.py

PDFテキスト化からNotebook生成までを一括実行するCLIスクリプト。

初期実装では後回しでもよい。

責務：

- `ocr_pdf_to_text.py` 相当の処理を実行する
- `text_to_notebook.py` 相当の処理を実行する
- `--theme` と `--mode` を受け取る

想定する主要関数：

```python
def parse_args() -> argparse.Namespace:
    pass

def main() -> None:
    pass
```

## 4.4 scripts/utility/config_loader.py

設定ファイルを読み込む。

責務：

- `config/pdfs.json` を読み込む
- JSONをPythonオブジェクトへ変換する
- 指定テーマの設定を取得する
- 必須項目の不足を検証する

想定する主要関数：

```python
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ThemeConfig:
    name: str
    pdf_dir: Path
    text_dir: Path
    notebook_dir: Path


def load_config(config_path: Path) -> dict:
    pass


def get_theme_config(config_path: Path, theme_name: str, project_root: Path) -> ThemeConfig:
    pass


def validate_theme_config(raw_theme: dict) -> None:
    pass
```

## 4.5 scripts/utility/path_utils.py

パス関連の共通処理を扱う。

責務：

- プロジェクトルートを取得する
- 出力ディレクトリを作成する
- 入力パスと出力パスの対応を作る

想定する主要関数：

```python
from pathlib import Path


def get_project_root() -> Path:
    pass


def ensure_dir(path: Path) -> None:
    pass


def build_output_path(input_path: Path, output_dir: Path, suffix: str) -> Path:
    pass
```

## 4.6 scripts/utility/pdf_utils.py

PDF関連処理を扱う。

責務：

- PDFファイル一覧を取得する
- PDFからページ単位でテキストを抽出する
- ページ区切り付きテキストを作る

初期実装では、テキスト抽出可能なPDFを対象とする。

想定する主要関数：

```python
from pathlib import Path


def list_pdf_files(pdf_dir: Path) -> list[Path]:
    pass


def extract_text_by_page(pdf_path: Path) -> list[str]:
    pass


def build_page_separated_text(pages: list[str]) -> str:
    pass


def save_text(text: str, output_path: Path) -> None:
    pass
```

## 4.7 scripts/utility/text_utils.py

OCR済みテキストの分割や読み書きを扱う。

責務：

- `.txt` ファイル一覧を取得する
- テキストファイルを読み込む
- ページ区切りごとに本文を分割する
- 空テキストかどうか判定する

想定する主要関数：

```python
from pathlib import Path


def list_text_files(text_dir: Path) -> list[Path]:
    pass


def read_text(path: Path) -> str:
    pass


def split_pages(text: str) -> list[tuple[int, str]]:
    pass


def is_empty_text(text: str) -> bool:
    pass
```

## 4.8 scripts/utility/notebook_utils.py

Notebook生成処理を扱う。

責務：

- メタ情報セルを作る
- Markdownセルを作る
- Notebook JSONを作る
- `.ipynb` として保存する

想定する主要関数：

```python
from pathlib import Path
from typing import Any


def build_metadata_cell(
    theme_name: str,
    source_name: str,
    mode: str,
    gemini_used: bool,
) -> dict[str, Any]:
    pass


def build_markdown_cell(source: str) -> dict[str, Any]:
    pass


def build_notebook(cells: list[dict[str, Any]]) -> dict[str, Any]:
    pass


def save_notebook(notebook: dict[str, Any], output_path: Path) -> None:
    pass
```

## 4.9 scripts/ai_clients/gemini_client.py

Gemini API通信を扱う。

責務：

- `.env` からAPIキーを読み込む
- プロンプトファイルを読み込む
- OCR済みテキストをGeminiへ渡す
- Geminiの返答テキストを返す

想定する主要関数：

```python
from pathlib import Path


class GeminiClient:
    def __init__(self, api_key: str) -> None:
        pass

    def restore_math_text(self, prompt: str, text: str) -> str:
        pass


def load_gemini_api_key() -> str:
    pass


def load_prompt(prompt_path: Path) -> str:
    pass
```

## 4.10 scripts/ai_clients/prompts/restore_math_text.md

Geminiに渡すプロンプト本文を置く。

内容は、OCR済みの日本語数学テキストをJupyter NotebookのMarkdownセルに貼れる形へ復元する指示とする。

## 5. 次に作成するテスト構成

次の段階では、以下のテストファイルを作成する。

```text
tests/
  test_config_loader.py
  test_path_utils.py
  test_pdf_utils.py
  test_text_utils.py
  test_notebook_utils.py
  test_gemini_client.py
  test_text_to_notebook.py
```

## 6. 各テストの方針

## 6.1 tests/test_config_loader.py

確認すること：

- `config/pdfs.json` を読み込める
- 指定テーマを取得できる
- 存在しないテーマはエラーになる
- 必須項目が不足している場合はエラーになる
- 相対パスがプロジェクトルート基準のPathになる

## 6.2 tests/test_path_utils.py

確認すること：

- プロジェクトルートを取得できる
- 出力ディレクトリを作成できる
- 入力ファイル名から出力ファイル名を作れる

## 6.3 tests/test_pdf_utils.py

確認すること：

- PDF一覧を取得できる
- PDF以外のファイルは除外される
- ファイル名順にソートされる
- ページ区切り付きテキストを作れる

PDFの実テキスト抽出は、初期テストでは最小限にする。

## 6.4 tests/test_text_utils.py

確認すること：

- `.txt` ファイル一覧を取得できる
- UTF-8でテキストを読める
- `===== PAGE n =====` 形式でページ分割できる
- 空テキストを判定できる

## 6.5 tests/test_notebook_utils.py

確認すること：

- Markdownセルを生成できる
- メタ情報セルを生成できる
- Notebook JSONを生成できる
- Notebook JSONに `cells` が含まれる
- `.ipynb` ファイルとして保存できる

## 6.6 tests/test_gemini_client.py

確認すること：

- プロンプトファイルを読み込める
- APIキーが存在しない場合はエラーになる
- Gemini API通信そのものは単体テストでは行わない

Geminiクライアントの通信部分はモック化する。

## 6.7 tests/test_text_to_notebook.py

確認すること：

- localモードでテキストからNotebookを生成できる
- geminiモードでGeminiクライアントをモックしてNotebookを生成できる
- 空テキストはスキップされる
- 出力先フォルダが自動作成される

## 7. 実装順序の詳細

## 7.1 第一段階: 共通処理の空実装

以下を作成する。

```text
scripts/utility/config_loader.py
scripts/utility/path_utils.py
scripts/utility/text_utils.py
scripts/utility/notebook_utils.py
```

目的：

- 設定読み込み
- パス処理
- テキスト分割
- Notebook生成

これらは外部APIに依存しないため、最初に作る。

## 7.2 第二段階: テスト作成

以下を作成する。

```text
tests/test_config_loader.py
tests/test_path_utils.py
tests/test_text_utils.py
tests/test_notebook_utils.py
```

目的：

- 空実装に対して期待仕様を固定する
- 実装時の迷いを減らす

## 7.3 第三段階: localモード実装

以下を作成する。

```text
scripts/text_to_notebook.py
```

目的：

- GeminiなしでNotebook生成できる状態にする
- `.txt` から `.ipynb` への変換を先に完成させる

## 7.4 第四段階: PDFテキスト化実装

以下を作成する。

```text
scripts/ocr_pdf_to_text.py
scripts/utility/pdf_utils.py
```

目的：

- PDFから `.txt` を生成する
- ページ区切り付きテキストを保存する

## 7.5 第五段階: Gemini連携の空実装

以下を作成する。

```text
scripts/ai_clients/gemini_client.py
scripts/ai_clients/prompts/restore_math_text.md
```

目的：

- Gemini通信部分をNotebook生成処理から分離する
- geminiモードのインターフェースを決める

## 7.6 第六段階: geminiモード実装

目的：

- OCR済みテキストをGeminiで補正する
- 補正後のMarkdown本文をNotebook化する

## 7.7 第七段階: Docker整備

以下を作成・更新する。

```text
Dockerfile
docker-compose.yml
requirements.txt
.env.example
```

目的：

- Python環境を固定する
- 必要ライブラリを整理する
- Docker上でCLIを実行できるようにする

## 8. 初期実装で想定するコマンド

## 8.1 PDFテキスト化

```bash
python scripts/ocr_pdf_to_text.py --theme sample_theme
```

## 8.2 Notebook生成 localモード

```bash
python scripts/text_to_notebook.py --theme sample_theme --mode local
```

## 8.3 Notebook生成 geminiモード

```bash
python scripts/text_to_notebook.py --theme sample_theme --mode gemini
```

## 8.4 テスト実行

```bash
pytest
```

## 8.5 ダンプ作成

```bash
python dumps/dump_all_files.py
```

## 9. 完了条件

初期実装の完了条件は以下。

- `config/pdfs.json` からテーマ設定を読める
- PDF一覧を取得できる
- PDFから `.txt` を生成できる
- `.txt` から `.ipynb` を生成できる
- localモードでNotebook生成できる
- geminiモードのインターフェースが存在する
- Gemini通信処理がNotebook生成処理から分離されている
- 主要な共通関数にpytestテストがある
- `pytest` が通る
- Docker上でコマンドを実行できる