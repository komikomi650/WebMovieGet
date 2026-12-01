[English](SETUP_GUIDE.md) | **日本語**

---

# WebMovieGet 導入・更新手順書（別PC向け）

別の Windows PC に **WebMovieGet** を導入・更新するための手順書です。
環境に合わせて「新規配置」または「既存環境の上書き更新」の手順を実施してください。

---

## 1. 新規配置手順（別のPCに新しく導入する場合）

### ステップ 1：Python（3.8以上）のインストール
1. [Python公式サイト](https://www.python.org/downloads/) からインストーラーをダウンロードして実行します。
2. インストール画面の下部にある **「Add python.exe to PATH」に必ずチェック** を入れてからインストールしてください。

### ステップ 2：JavaScript ランタイム（Deno）のインストール
現在の `yt-dlp` が YouTube の暗号化（JSチャレンジ）を解くために必要です。
PowerShell またはコマンドプロンプトを開き、以下を実行します（すでに Node.js が入っているPCでは代用可能な場合があります）。

```powershell
winget install DenoLand.Deno
```

### ステップ 3：ツール一式の配置
1. GitHub（`https://github.com/komikomi650/WebMovieGet`）から「Code → Download ZIP」でダウンロードして任意のフォルダに展開するか、`git clone` します。

### ステップ 4：初期セットアップの実行
1. フォルダ内の **`setup.bat`**（または `簡単初期設定.bat`）をダブルクリックします。
2. 確認画面で `Y` を入力して Enter を押すと、最新の `yt-dlp` と `ffmpeg.exe` / `ffprobe.exe` が自動でセットアップされます。

### ステップ 5：`cookies.txt` の配置（推奨・Bot認証対策）
Chrome や Edge を開いたままでも安定してダウンロードできるよう、事前に `cookies.txt` を配置しておくことをおすすめします。
1. Chrome または Edge で YouTube にログインした状態で、拡張機能（「Get cookies.txt LOCALLY」など）を使って `cookies.txt` を書き出します。
2. 書き出した `cookies.txt` を `WebMovieGet.pyw` と**同じフォルダ内**に置きます。
   - ※ 別のPCで用意した `cookies.txt` をコピーして使うことも可能です。
   - ※ `WebMovieGet.pyw` は自身が置かれているフォルダを自動参照するため、フォルダの場所を固定する必要はありません。

### ステップ 6：起動（高齢者向けの運用ヒント）
1. **`run.bat`** をダブルクリックして起動します。
2. 高齢者の方が使う場合は、`run.bat` を右クリック →「ショートカットの作成」でデスクトップにショートカットを置き、「動画保存」など分かりやすい名前に変更しておくと操作しやすくなります。

---

## 2. 既存環境の上書き更新手順（前バージョンがすでに配置されている場合）

すでに前バージョンが動作しているPCでは、Python や FFmpeg の再インストールは不要です。以下の手順だけ実施してください。

### ステップ 1：`WebMovieGet.pyw` を最新版に差し替える
- **`git clone` で管理している場合**：
  フォルダ内で以下を実行します。
  ```powershell
  git pull
  ```
- **フォルダコピーで運用している場合**：
  最新版の **`WebMovieGet.pyw`** だけを上書きコピーします。
  - ※ `config.json`（保存先設定）や `history.json`（保存履歴）はそのまま残るため、設定や履歴は消えません。

### ステップ 2：`yt-dlp` を最新版に更新する
別PC側の `yt-dlp` も古くなっている可能性が高いため、PowerShell またはコマンドプロンプトで以下を実行します。

```powershell
python -m pip install -U yt-dlp
```

（※ `setup.bat` を再実行しても同じ更新が行われます。`ffmpeg.exe` が既にある場合はスキップされます。）

### ステップ 3：Deno をインストールする（未導入の場合）
YouTube の JS チャレンジ解決のため、未導入の場合は以下を実行します。

```powershell
winget install DenoLand.Deno
```

### ステップ 4：`cookies.txt` を配置する（Bot認証が出る場合）
Bot認証エラーが出る場合は、`WebMovieGet.pyw` と同じフォルダに `cookies.txt` を配置してください。
`cookies.txt` が置かれていれば起動時・ダウンロード時に自動で読み込まれます。
