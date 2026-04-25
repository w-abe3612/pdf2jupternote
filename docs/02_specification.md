# pdf2jupternote 実装仕様

## 1. フォルダ構成

初期実装で想定するフォルダ構成は以下とする。

```text
pdf2jupternote/
  notebook/
  config/
    pdfs.json
  data/
    sample_theme/
      pdf/
        sample.pdf
      text/
        sample.txt
      notebooks/
        sample.ipynb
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
      config_loader.py
      path_utils.py
      pdf_utils.py
      notebook_utils.py
      text_utils.py
  tests/
  .env
  .env.example
  .gitignore
  Dockerfile
  docker-compose.yml
  README.md
  requirements.txt
```

## 2. フォルダの役割

### notebook/

生成済みNotebookを手動でコピーして閲覧する場所。

自動生成の正式な出力先ではない。

### config/

設定ファイルを置く。

初期実装では `config/pdfs.json` を使用する。

### data/

PDF、OCR済みテキスト、Notebookをテーマ単位で管理する。

### docs/

仕様書を置く。

README.mdには書かない詳細仕様、設計方針、処理フロー、データ構造、今後の実装方針を管理する。

### dumps/

ソースコード全体のダンプと、次回依頼用プロンプトテンプレートを出力するためのフォルダ。

### scripts/

実行スクリプトと共通処理を置く。

### scripts/ai_clients/

AIクライアント関連の処理を置く。

初期実装ではGeminiを想定する。

### scripts/ai_clients/prompts/

Geminiに渡すプロンプト本文を保存する。

長いプロンプトはPythonコードへ直接埋め込まない。

### scripts/utility/

設定読み込み、パス解決、PDF処理、Notebook生成、テキスト処理などの共通関数を置く。

### tests/

pytestによる単体テストを置く。

## 3. 表記ゆれの統一

以下の表記に統一する。

| 用途 | 採用する表記 |
|---|---|
| プロジェクト名 | `pdf2jupternote` |
| Notebook出力フォルダ | `notebooks` |
| READMEファイル | `README.md` |
| OCR済みテキスト拡張子 | `.txt` |
| Jupyter Notebook拡張子 | `.ipynb` |

`jupter` という表記は使用しない。

## 4. 設定ファイル仕様

### 4.1 配置場所

設定ファイルは以下に置く。

```text
config/pdfs.json
```

### 4.2 基本形式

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

### 4.3 必須項目

各テーマ設定には以下を必須とする。

| 項目 | 内容 |
|---|---|
| `name` | テーマ名 |
| `pdf_dir` | 入力PDFフォルダ |
| `text_dir` | OCR済みテキスト出力フォルダ |
| `notebook_dir` | Notebook出力フォルダ |

### 4.4 テーマ名

`--theme` で指定する名前と `name` が一致するテーマを処理対象にする。

```bash
python scripts/ocr_pdf_to_text.py --theme sample_theme
```

### 4.5 パスの扱い

- `pdf_dir`
- `text_dir`
- `notebook_dir`

上記はプロジェクトルートからの相対パスとして扱う。

## 5. 入力PDF仕様

### 5.1 入力場所

PDFはテーマごとの `pdf/` フォルダに置く。

```text
data/<theme>/pdf/
```

例：

```text
data/sample_theme/pdf/sample.pdf
```

### 5.2 対象ファイル

拡張子 `.pdf` のファイルを対象とする。

### 5.3 初期実装のPDF対象範囲

初期実装では、テキスト抽出可能なPDFを主対象とする。

画像PDFに対する本格OCRは後続フェーズとする。

### 5.4 PDFが存在しない場合

指定テーマの `pdf_dir` にPDFが存在しない場合は、エラーメッセージを表示して処理を終了する。

空のNotebookは作成しない。

## 6. OCR済みテキスト仕様

### 6.1 出力場所

OCR済みまたは抽出済みテキストは以下に保存する。

```text
data/<theme>/text/
```

### 6.2 ファイル名

PDFと同じベース名を使用する。

```text
data/sample_theme/pdf/sample.pdf
data/sample_theme/text/sample.txt
```

### 6.3 文字コード

UTF-8とする。

### 6.4 ページ区切り

OCR済みテキストにはページ区切りを残す。

形式は以下とする。

```text
===== PAGE 1 =====
本文...

===== PAGE 2 =====
本文...
```

### 6.5 ページ単位の失敗

PDFの特定ページでテキスト化に失敗した場合、処理全体は止めず、該当ページにエラーコメントを残す。

```text
===== PAGE 3 =====
[ERROR] Failed to extract text from page 3: エラー内容
```

### 6.6 空テキスト

抽出結果が空の場合は警告を出す。

初期実装では、空のテキストファイルからNotebookは生成しない。

## 7. Notebook生成仕様

### 7.1 出力場所

Notebookは以下に保存する。

```text
data/<theme>/notebooks/
```

### 7.2 ファイル名

PDFまたはテキストファイルと同じベース名を使用する。

```text
data/sample_theme/text/sample.txt
data/sample_theme/notebooks/sample.ipynb
```

### 7.3 Notebook形式

Jupyter Notebook形式のJSONとして保存する。

拡張子は `.ipynb` とする。

### 7.4 セル構成

初期実装ではMarkdownセルのみで構成する。

コードセルは作成しない。

### 7.5 先頭メタ情報セル

Notebookの先頭にメタ情報セルを置く。

記載内容は以下とする。

- テーマ名
- 元PDF名または元テキスト名
- 生成日時
- 変換モード
- Gemini使用有無

例：

```markdown
# sample

- Theme: sample_theme
- Source: sample.pdf
- Generated at: 2026-04-25 14:39:31
- Mode: local
- Gemini: false
```

### 7.6 本文セル

ページ区切りごとにMarkdownセルを作成する。

原則として、1ページを1Markdownセルにする。

### 7.7 数式表記

Markdown上で表示できるLaTeX形式を使用する。

- 文中の短い数式は `$...$`
- 独立した数式は `$$...$$`

### 7.8 上書き方針

初期実装では、同名の出力ファイルが存在する場合は上書きする。

バックアップや差分保存は後続フェーズで検討する。

## 8. 変換モード仕様

## 8.1 localモード

Gemini APIを使用しない。

OCR済みテキストをそのままMarkdownセルへ変換する。

主な用途は以下。

- APIキーなしでNotebook生成を確認する
- 単体テストしやすくする
- Notebook構造の妥当性を確認する

実行例：

```bash
python scripts/text_to_notebook.py --theme sample_theme --mode local
```

## 8.2 geminiモード

Gemini APIを使用する。

OCR済みテキストをページ単位でGeminiへ渡し、補正後のMarkdown本文をNotebook化する。

補正対象は以下。

- OCR誤認識
- 文字化け
- 記号崩れ
- 添字崩れ
- 改行崩れ
- 数式崩れ
- 数学的に不自然な表現

実行例：

```bash
python scripts/text_to_notebook.py --theme sample_theme --mode gemini
```

## 9. Gemini連携仕様

### 9.1 APIキー

Gemini APIキーは `.env` で管理する。

```env
GEMINI_API_KEY=your_api_key_here
```

`.env` はGit管理しない。

`.env.example` には環境変数名だけを記載する。

```env
GEMINI_API_KEY=
```

### 9.2 Geminiクライアント

Gemini APIとの通信処理は以下に置く。

```text
scripts/ai_clients/gemini_client.py
```

Notebook変換処理本体から分離し、将来的にAIモデルを差し替えやすくする。

### 9.3 プロンプト配置

Geminiに渡すプロンプトは以下に置く。

```text
scripts/ai_clients/prompts/restore_math_text.md
```

### 9.4 プロンプト方針

プロンプトでは以下を指示する。

- 数式を含む日本語数学テキストを自然な形に復元する
- OCR由来の文字化け、記号崩れ、添字崩れ、改行崩れを修正する
- Jupyter NotebookのMarkdownセルに貼れる形にする
- 元の意味を変えない
- 不要な解説や感想を書かない
- 出力は復元後の本文のみとする

### 9.5 Gemini接続テスト

Gemini接続テストでは、以下のみ確認する。

- `.env` からAPIキーが読める
- 短いテキストを送信できる
- Geminiから返答を受け取れる

PDF処理やNotebook生成はGemini接続テストには含めない。

## 10. CLI仕様

### 10.1 PDFテキスト化

```bash
python scripts/ocr_pdf_to_text.py --theme sample_theme
```

指定テーマの `pdf_dir` を読み、`text_dir` に `.txt` を出力する。

### 10.2 Notebook生成 localモード

```bash
python scripts/text_to_notebook.py --theme sample_theme --mode local
```

指定テーマの `text_dir` を読み、`notebook_dir` に `.ipynb` を出力する。

### 10.3 Notebook生成 geminiモード

```bash
python scripts/text_to_notebook.py --theme sample_theme --mode gemini
```

指定テーマの `text_dir` を読み、Geminiで補正したうえで `notebook_dir` に `.ipynb` を出力する。

### 10.4 将来の一括実行

後続フェーズで以下を追加する。

```bash
python scripts/run_pipeline.py --theme sample_theme --mode gemini
```

このコマンドでは、PDFテキスト化からNotebook生成までを一括実行する。

## 11. エラー処理

### 11.1 設定ファイルが存在しない

`config/pdfs.json` が存在しない場合はエラーとする。

### 11.2 テーマが存在しない

指定された `--theme` が `config/pdfs.json` に存在しない場合はエラーとする。

### 11.3 PDFフォルダが存在しない

`pdf_dir` が存在しない場合はエラーとする。

### 11.4 PDFが存在しない

`pdf_dir` にPDFが1件も存在しない場合はエラーとする。

### 11.5 出力先フォルダが存在しない

`text_dir` や `notebook_dir` が存在しない場合は自動作成する。

### 11.6 OCR済みテキストが空

空のテキストファイルはNotebook生成対象からスキップする。

### 11.7 Gemini APIエラー

geminiモードでAPIエラーが発生した場合、対象ページの変換に失敗したことを分かる形でエラーを出す。

初期実装では、Gemini失敗時の自動リトライは必須としない。

## 12. テスト方針

テストフレームワークは pytest を使用する。

単体テストでは外部API通信を行わない。

Geminiを使う処理はモック化する。

初期実装でテスト対象とするものは以下。

- 設定ファイルの読み込み
- テーマ取得
- 入出力パスの生成
- PDFファイル一覧の取得
- ページ区切り付きテキストの分割
- Notebook JSON構造の生成
- `.ipynb` ファイル保存
- プロンプトファイルの読み込み
- localモードの変換処理
- Geminiクライアントをモックしたgeminiモードの変換処理