# pdf2jupternote# pdf2jupternote

PDF教材をテキスト化し、Jupyter Notebook 形式に変換するための個人用CLIツールです。

数学や数式を含むPDF教材を、ChatGPTに質問しながら学習しやすい形へ整えることを目的としています。

詳細な仕様は `docs/` にまとめています。  
この `README.md` は仕様書ではなく、使い方とコマンドをまとめたチートシートです。

---

## 1. このツールでできること

初期実装では、以下ができます。

- テキスト抽出可能なPDFを `.txt` に変換する
- ページ区切り付きのOCR済みテキストを作成する
- `.txt` から Jupyter Notebook の `.ipynb` を生成する
- Geminiを使わない `local` モードでNotebookを生成する
- Geminiを使う `gemini` モードでOCR済みテキストを補正してNotebook化する
- Docker上でテストや変換コマンドを実行する
- プロジェクト全体のソースコードを `dumps/output/` にダンプする

---

## 2. まだできないこと

初期実装では、以下は対象外です。

- 画像PDFに対する本格OCR
- PDF内の図表や画像の抽出
- PDF画像のNotebook埋め込み
- 複数テーマの一括処理
- GUI化
- Webアプリ化
- Docker内でのJupyter Notebook起動
- Notebookへのコードセル自動生成

画像PDFに対するOCR精度改善は、後続フェーズで対応予定です。

---

## 3. フォルダ構成

主なフォルダ構成は以下です。

```text
pdf2jupternote/
  config/
    pdfs.json
  data/
    sample_theme/
      pdf/
      text/
      notebooks/
  docs/
    01_overview.md
    02_specification.md
    03_implementation_plan.md
  dumps/
    dump_all_files.py
    output/
  scripts/
    ocr_pdf_to_text.py
    text_to_notebook.py
    run_pipeline.py
    ai_clients/
      gemini_client.py
      prompts/
        restore_math_text.md
    utility/
  tests/
  Dockerfile
  docker-compose.yml
  requirements.txt
  README.md
```

---

## 4. 各フォルダの役割

| パス | 役割 |
|---|---|
| `config/` | テーマごとの入出力設定を置く |
| `data/<theme>/pdf/` | 元PDFを置く |
| `data/<theme>/text/` | PDFから抽出した `.txt` を出力する |
| `data/<theme>/notebooks/` | 生成した `.ipynb` を出力する |
| `docs/` | 詳細仕様書を置く |
| `dumps/` | プロジェクト全体のダンプ作成スクリプトを置く |
| `scripts/` | 実行スクリプトと共通処理を置く |
| `tests/` | pytest の単体テストを置く |

---

## 5. Dockerセットアップ

このプロジェクトは Docker で実行する想定です。

まず、プロジェクト直下で以下を実行します。

```bash
docker compose build
```

Pythonや必要ライブラリはDockerイメージ内にインストールされます。

---

## 6. テスト実行

```bash
docker compose run --rm app pytest
```

テストが通ることを確認してから、PDF変換やNotebook生成を実行してください。

---

## 7. 設定ファイル

テーマごとの入出力フォルダは `config/pdfs.json` で定義します。

初期状態では以下のような設定です。

```json
{
  "themes": [
    {
      "name": "sample_theme",
      "pdf_dir": "data/sample_theme/pdf",
      "text_dir": "data/sample_theme/text",
      "notebook_dir": "data/sample_theme/notebooks"
    }
  ]
}
```

各項目の意味は以下です。

| 項目 | 内容 |
|---|---|
| `name` | テーマ名。CLIの `--theme` で指定する |
| `pdf_dir` | 入力PDFフォルダ |
| `text_dir` | OCR済みテキストの出力先 |
| `notebook_dir` | Notebookの出力先 |

---

## 8. PDFの配置

PDFは以下に置きます。

```text
data/sample_theme/pdf/
```

例：

```text
data/sample_theme/pdf/sample.pdf
```

`sample_theme` 以外のテーマを使う場合は、`config/pdfs.json` にテーマ設定を追加してください。

---

## 9. PDFをテキスト化する

PDFからページ区切り付き `.txt` を作成します。

```bash
docker compose run --rm app python scripts/ocr_pdf_to_text.py --theme sample_theme
```

出力先は以下です。

```text
data/sample_theme/text/
```

出力例：

```text
data/sample_theme/text/sample.txt
```

テキスト内には、以下のようなページ区切りが入ります。

```text
===== PAGE 1 =====
本文...

===== PAGE 2 =====
本文...
```

---

## 10. Notebookを生成する local モード

Geminiを使わず、OCR済みテキストをそのままNotebook化します。

```bash
docker compose run --rm app python scripts/text_to_notebook.py --theme sample_theme --mode local
```

出力先は以下です。

```text
data/sample_theme/notebooks/
```

出力例：

```text
data/sample_theme/notebooks/sample.ipynb
```

---

## 11. Notebookを生成する gemini モード

Geminiを使ってOCR済みテキストを補正してからNotebook化します。

```bash
docker compose run --rm app python scripts/text_to_notebook.py --theme sample_theme --mode gemini
```

`gemini` モードを使うには `.env` に `GEMINI_API_KEY` が必要です。

---

## 12. `.env` の作り方

プロジェクト直下に `.env` を作成します。

```env
GEMINI_API_KEY=your_api_key_here
```

`.env` はGit管理しません。  
必要な環境変数名だけを確認したい場合は `.env.example` を見てください。

```env
GEMINI_API_KEY=
```

Geminiのモデルを変えたい場合は、必要に応じて以下も指定できます。

```env
GEMINI_MODEL=gemini-3-flash-preview
```

---

## 13. localモードとgeminiモードの違い

| モード | Gemini使用 | 内容 |
|---|---:|---|
| `local` | なし | OCR済みテキストをそのままMarkdownセル化する |
| `gemini` | あり | OCR済みテキストをGeminiで補正してからMarkdownセル化する |

まずは `local` モードでNotebook生成を確認し、その後 `gemini` モードを使うのがおすすめです。

---

## 14. 一括実行

PDFテキスト化からNotebook生成まで一括で実行する場合は、以下を使います。

```bash
docker compose run --rm app python scripts/run_pipeline.py --theme sample_theme --mode local
```

Geminiを使う場合：

```bash
docker compose run --rm app python scripts/run_pipeline.py --theme sample_theme --mode gemini
```

---

## 15. ダンプ作成

現在のプロジェクト全体をテキストファイルにまとめます。

```bash
docker compose run --rm app python dumps/dump_all_files.py
```

出力先は以下です。

```text
dumps/output/
```

出力例：

```text
dumps/output/pdf2jupternote_dump_YYYY-MM-DD_HHMMSS.txt
dumps/output/next_prompt_template.txt
```

次回ChatGPTへ修正依頼を出すときは、このダンプファイルを参照します。

---

## 16. よく使うコマンド

### Dockerビルド

```bash
docker compose build
```

### テスト実行

```bash
docker compose run --rm app pytest
```

### ダンプ作成

```bash
docker compose run --rm app python dumps/dump_all_files.py
```

### PDFをテキスト化

```bash
docker compose run --rm app python scripts/ocr_pdf_to_text.py --theme sample_theme
```

### Notebook生成 local モード

```bash
docker compose run --rm app python scripts/text_to_notebook.py --theme sample_theme --mode local
```

### Notebook生成 gemini モード

```bash
docker compose run --rm app python scripts/text_to_notebook.py --theme sample_theme --mode gemini
```

### 一括実行 local モード

```bash
docker compose run --rm app python scripts/run_pipeline.py --theme sample_theme --mode local
```

### 一括実行 gemini モード

```bash
docker compose run --rm app python scripts/run_pipeline.py --theme sample_theme --mode gemini
```

---

## 17. Windows PowerShellでの使い方

PowerShellでも、基本的には同じコマンドを使えます。

```powershell
docker compose build
```

```powershell
docker compose run --rm app pytest
```

```powershell
docker compose run --rm app python scripts/text_to_notebook.py --theme sample_theme --mode local
```

`.env` を作る場合は、プロジェクト直下に `.env` ファイルを作成し、以下を書きます。

```env
GEMINI_API_KEY=your_api_key_here
```

---

## 18. トラブルシューティング

### `Theme not found` と表示される

`--theme` で指定したテーマ名が `config/pdfs.json` に存在しない可能性があります。

確認してください。

```json
{
  "name": "sample_theme"
}
```

実行例：

```bash
docker compose run --rm app python scripts/text_to_notebook.py --theme sample_theme --mode local
```

---

### PDFが見つからない

PDFは以下に置いてください。

```text
data/sample_theme/pdf/
```

例：

```text
data/sample_theme/pdf/sample.pdf
```

---

### OCR済みテキストが見つからない

Notebook生成の前に、PDFテキスト化を実行してください。

```bash
docker compose run --rm app python scripts/ocr_pdf_to_text.py --theme sample_theme
```

---

### `GEMINI_API_KEY` がないと言われる

`gemini` モードでは `.env` が必要です。

```env
GEMINI_API_KEY=your_api_key_here
```

APIキーを使わずに動作確認したい場合は、`local` モードを使ってください。

```bash
docker compose run --rm app python scripts/text_to_notebook.py --theme sample_theme --mode local
```

---

### import エラーが出る

Docker実行では `PYTHONPATH=/app/scripts` を設定しています。

基本的には以下のように Docker 経由で実行してください。

```bash
docker compose run --rm app pytest
```

ローカルで直接実行する場合は、環境によって `PYTHONPATH` の設定が必要になることがあります。

---

### 画像PDFから文字が抽出できない

初期実装では、主にテキスト抽出可能なPDFを対象としています。

画像PDFに対する本格OCRは後続フェーズで対応予定です。

---

## 19. 仕様書

詳細な仕様は `docs/` にあります。

```text
docs/
  01_overview.md
  02_specification.md
  03_implementation_plan.md
```

`README.md` は使い方メモです。  
仕様や設計方針を確認したい場合は、`docs/` を参照してください。