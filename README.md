# github-pdf-text-extractor

`git clone` や `git pull` を行わずに、指定した GitHub リポジトリ内の `.pdf` ファイルを動的に検出し、メモリ上でテキストデータのみを抽出して `.txt` ファイルとして出力する Python スクリプトです。

## 動作要件

- Python 3.10 以上
- GitHub Personal Access Token（対象リポジトリの読み取り権限）
  - **Fine-grained PAT**: Repository permissions の `Contents` を `Read-only`
  - **Classic PAT**: `repo` スコープ

## セットアップ

```bash
python -m venv .venv
source .venv/bin/activate
pip install --upgrade -r requirements.txt
```

`.env_sample` をコピーして `.env` ファイルを作成し、`GITHUB_TOKEN`・`GITHUB_OWNER`・`GITHUB_REPO` を設定します。

```bash
cp .env_sample .env
```

```env
GITHUB_TOKEN=your_github_token_here
GITHUB_OWNER=your_github_owner
GITHUB_REPO=your_github_repo
```

## 使い方

```bash
.venv/bin/python main.py
```

リポジトリ内のすべての `.pdf` ファイルからテキストが抽出され、`texts/` ディレクトリ配下に元のディレクトリ構成を保ったまま `.txt`（UTF-8）として保存されます。
