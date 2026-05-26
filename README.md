# article-x-automation

Claude (Opus 4.7) で記事を生成し、要約を 1 ツイートとして X (旧 Twitter) に自動投稿する仕組み。
GitHub Actions のスケジュール実行で毎日 1 本を想定。

## 仕組み

1. `config/genres.json` からジャンルをランダムに選択 (または手動指定)
2. Claude にジャンルを渡して 500〜800 字の記事を生成
3. 同じ記事を Claude に渡して、140 字以内のツイートに要約
4. X API v2 でツイートを投稿

## セットアップ

### 1. X API の認証情報を取得

X に投稿するには **Twitter API v2** のアプリ + **書き込み権限付きの User Access Token** が必要です。

1. <https://developer.x.com/en/portal/dashboard> でアプリを作成
   - Free プランで POST /2/tweets が使えます (月 500 投稿まで)
2. 作成したアプリの **User authentication settings** で:
   - App permissions を **Read and write** に変更
   - Type of App は **Web App, Automated App or Bot** などを選択
3. **Keys and tokens** タブから以下 4 つを取得:
   - `API Key` → `TWITTER_API_KEY`
   - `API Key Secret` → `TWITTER_API_SECRET`
   - `Access Token` → `TWITTER_ACCESS_TOKEN`
   - `Access Token Secret` → `TWITTER_ACCESS_TOKEN_SECRET`

> Access Token は **Read and write 権限に変更したあと** に再生成しないと、投稿時に 403 になります。

### 2. Anthropic API キーを取得

<https://console.anthropic.com/> で API キーを発行 → `ANTHROPIC_API_KEY`

### 3. GitHub Secrets に登録

リポジトリの Settings → Secrets and variables → Actions で以下を登録:

- `ANTHROPIC_API_KEY`
- `TWITTER_API_KEY`
- `TWITTER_API_SECRET`
- `TWITTER_ACCESS_TOKEN`
- `TWITTER_ACCESS_TOKEN_SECRET`

## ローカルで動かす

```sh
npm install
cp .env.example .env  # 各キーを記入
npm run dry           # 生成だけして投稿しない
npm start             # 実際に投稿
```

`.env` を読み込ませる場合は `node --env-file=.env --import=tsx src/index.ts` のように起動するか、`direnv` などを使ってください。

## GitHub Actions

`.github/workflows/post.yml` が以下のトリガーで動きます:

- 毎日 00:00 UTC (= 09:00 JST) の cron
- 手動実行 (`workflow_dispatch`)
  - `genre` 入力でジャンルを上書き
  - `dry_run` チェックで投稿せず生成内容だけログに出す

スケジュールを変えたい場合は `cron` 式を編集してください。

## ジャンルを変える

`config/genres.json` を編集 (1 行 1 ジャンル)。実行時に環境変数 `GENRE` を渡すとそのジャンルが優先されます。

## ファイル構成

- `src/index.ts` — メインスクリプト (記事生成 → 要約 → 投稿)
- `config/genres.json` — ジャンル一覧
- `.github/workflows/post.yml` — スケジュール実行
