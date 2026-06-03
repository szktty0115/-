# sns-optimizer

**ポスト → インプチェック → 改善 → ループ** で SNS 投稿を自動最適化する Python MVP。

投稿し、インプレッション/エンゲージメントを取得し、その実績を踏まえて次の投稿を
生成し直す——というループを回して、投稿の成績を伸ばしていきます。

```
   ┌──────────────────────────────────────────────────┐
   │                                                   │
   ▼                                                   │
ポスト ───────▶ インプチェック ───────▶ 改善 ──────────┘
(publish)      (fetch metrics)      (LLM が次の1本を生成)
```

API キーが無くても **mock プロバイダ** で即座に動きます。`X_*` / `ANTHROPIC_API_KEY`
を設定すると、本物の X(Twitter) 投稿 + Claude による改善に切り替わります。

## クイックスタート（キー不要）

```bash
pip install -e .            # 依存ゼロ。dev には: pip install -e '.[dev]'
python -m sns_optimizer run --topic "毎日の小さな習慣で人生を変える方法" -n 6
python -m sns_optimizer report
```

出力例（mock）:

```
[ 1] imp=   855  eng=  10  率= 1.2%  score=1105 ★最高   ← 素のトピック（改善前）
[ 3] imp=  2263  eng= 159  率= 7.0%  score=6238 ★最高   ← フック+問いかけ+数字+絵文字+#
...
スコア改善: 初回比 +465%
```

## 仕組み

| ステップ | 役割 | mock | 本番 |
|---|---|---|---|
| ポスト | 投稿する | `MockSNSClient` | X API v2 (`tweepy`) |
| インプチェック | 反応を取得 | 内容品質＋ノイズで生成 | `non_public_metrics` 等 |
| 改善 | 次の1本を生成 | 特徴ベースのヒューリスティック | Claude (Anthropic SDK) |
| ループ | 履歴を蓄積し繰り返す | `HistoryStore` (JSON) | 同左 |

**スコア** = `impressions + engagements × 25`（リーチと反応率の両立）。改善器は履歴を
成績順で受け取り、成績の良い投稿の特徴を踏まえて次を作ります。履歴は `data/history.json`
に永続化され、再実行のたびに学習が積み上がります。

## 本番 API に切り替える

`.env.example` をコピーして値を埋め、環境変数として読み込みます。

```bash
pip install -e '.[x,claude]'

export SNS_PROVIDER=x LLM_PROVIDER=claude
export X_API_KEY=... X_API_SECRET=... X_ACCESS_TOKEN=... X_ACCESS_SECRET=...
export ANTHROPIC_API_KEY=...
export CHECK_DELAY_SECONDS=3600   # 投稿してからインプを測るまでの待機（任意）

python -m sns_optimizer run -t "新機能のお知らせ" -n 3
```

- X はインプレッション等の非公開メトリクスを **自分のツイート** で読むため、OAuth 1.0a
  ユーザーコンテキスト（4 つのキー）が必要です。
- キーが揃っていれば `SNS_PROVIDER` / `LLM_PROVIDER` 未指定でも自動的に本番側へ切替わります。

> ⚠️ `run` は **実際に投稿します**。本番プロバイダで試す前に少数の `-n` で確認してください。

## 構成

```
sns_optimizer/
  optimizer.py     # ループ本体（run_once / run）
  models.py        # Post / Metrics / Record
  analysis.py      # 投稿の特徴抽出・品質ヒューリスティック
  store.py         # JSON 永続化
  config.py        # 環境変数設定
  cli.py           # run / report コマンド
  clients/         # SNS バックエンド（mock, x）
  llm/             # 改善器（mock, claude）
tests/             # pytest（pip install -e '.[dev]'）
```

## テスト

```bash
pip install -e '.[dev]'
pytest -q
```

## 拡張ポイント

- 新しい SNS は `clients/base.SNSClient` を実装して `clients/__init__.build_sns_client` に登録。
- 改善ロジックは `llm/base.Improver` を実装して差し替え。
- スコア関数は `models.Metrics.score` を編集（例: 保存・クリックを重視）。
