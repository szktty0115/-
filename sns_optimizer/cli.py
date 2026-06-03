"""Command-line entry point.

    python -m sns_optimizer run --topic "..." --iterations 5
    python -m sns_optimizer report
"""
from __future__ import annotations

import argparse
import sys

from .analysis import extract_features
from .config import Config
from .models import Record
from .optimizer import IterationResult, build_optimizer
from .store import HistoryStore


def _fmt_metrics(r: Record) -> str:
    m = r.metrics
    return (
        f"imp={m.impressions:>6}  eng={m.engagements:>4}  "
        f"率={m.engagement_rate:5.1%}  score={m.score:>8.0f}"
    )


def _on_progress(i: int, res: IterationResult) -> None:
    r = res.record
    preview = r.post.text.replace("\n", " ↩ ")
    if len(preview) > 60:
        preview = preview[:57] + "..."
    improved = "★最高" if res.best_so_far is r else ""
    print(f"[{i:>2}] {_fmt_metrics(r)} {improved}")
    print(f"     {preview}")


def _cmd_run(config: Config, args: argparse.Namespace) -> int:
    config.iterations = args.iterations
    config.seed_topic = args.topic
    if args.sns:
        config.sns_provider = args.sns
    if args.llm:
        config.llm_provider = args.llm

    print(
        f"SNS={config.sns_provider}  LLM={config.llm_provider}  "
        f"iterations={config.iterations}\nトピック: {config.seed_topic}\n"
        + "-" * 60
    )
    optimizer = build_optimizer(config)
    history = optimizer.run(
        config.seed_topic, config.iterations, on_progress=_on_progress
    )
    _print_summary(history)
    return 0


def _cmd_report(config: Config, args: argparse.Namespace) -> int:
    history = HistoryStore(config.data_path).load()
    if not history:
        print("履歴がありません。まず `run` を実行してください。")
        return 1
    _print_summary(history)
    return 0


def _print_summary(history: list[Record]) -> None:
    if not history:
        return
    best = max(history, key=lambda r: r.metrics.score)
    first = history[0]
    print("-" * 60)
    print(f"投稿数: {len(history)}")
    if best.metrics.score and first.metrics.score:
        lift = (best.metrics.score / first.metrics.score - 1) * 100
        print(f"スコア改善: 初回比 {lift:+.0f}%")
    print(f"ベスト投稿 ({_fmt_metrics(best)}):")
    print("  " + best.post.text.replace("\n", "\n  "))
    feats = extract_features(best.post.text)
    on = [k for k, v in feats.items() if k.startswith("has_") and v]
    print(f"  特徴: {', '.join(on) or 'なし'}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sns_optimizer",
        description="ポスト→インプチェック→改善→ループ で SNS 投稿を最適化する",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="最適化ループを実行")
    p_run.add_argument("--topic", "-t", default=Config().seed_topic, help="投稿テーマ")
    p_run.add_argument("--iterations", "-n", type=int, default=Config().iterations)
    p_run.add_argument("--sns", choices=["mock", "x"], help="SNS プロバイダ")
    p_run.add_argument("--llm", choices=["mock", "claude"], help="改善 LLM")

    sub.add_parser("report", help="保存済み履歴のサマリを表示")

    args = parser.parse_args(argv)
    config = Config.from_env()

    if args.command == "run":
        return _cmd_run(config, args)
    if args.command == "report":
        return _cmd_report(config, args)
    parser.error(f"unknown command {args.command!r}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
