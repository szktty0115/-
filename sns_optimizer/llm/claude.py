"""Claude-backed improver via the Anthropic SDK (optional dependency).

It feeds the topic plus the performance of recent posts to Claude and asks for
one improved post. The model sees which past posts earned the most
impressions/engagement and is told to build on what worked.
"""
from __future__ import annotations

from ..config import Config
from ..models import Record

_SYSTEM = (
    "あなたはSNS（X/Twitter）のグロース担当です。与えられたトピックと、"
    "過去投稿の実績（インプレッション・エンゲージメント）を踏まえ、"
    "次に投稿すべき1本だけを日本語で出力します。"
    "うまくいった投稿の特徴を踏まえて改善してください。"
    "出力は投稿本文のみ。前置き・解説・引用符は不要。280字以内。"
)


class ClaudeImprover:
    name = "claude"

    def __init__(self, config: Config):
        try:
            import anthropic  # noqa: F401
        except ImportError as exc:  # pragma: no cover - depends on extra
            raise RuntimeError(
                "The 'claude' LLM provider needs anthropic. "
                "Install with: pip install '.[claude]'"
            ) from exc
        import anthropic

        if not config.anthropic_api_key:
            raise RuntimeError("Missing ANTHROPIC_API_KEY for the 'claude' provider")
        self._client = anthropic.Anthropic(api_key=config.anthropic_api_key)
        self._model = config.claude_model

    def _history_block(self, history: list[Record]) -> str:
        if not history:
            return "（まだ投稿実績はありません。最初の1本を作ってください。）"
        ranked = sorted(history, key=lambda r: r.metrics.score, reverse=True)
        lines = ["これまでの投稿と実績（成績の良い順）:"]
        for i, r in enumerate(ranked[:8], 1):
            m = r.metrics
            lines.append(
                f"{i}. imp={m.impressions} eng={m.engagements} "
                f"率={m.engagement_rate:.1%}\n   本文: {r.post.text!r}"
            )
        return "\n".join(lines)

    def generate(self, topic: str, history: list[Record]) -> str:
        prompt = (
            f"トピック: {topic}\n\n"
            f"{self._history_block(history)}\n\n"
            "上記を踏まえ、次に投稿する1本を出力してください。"
        )
        resp = self._client.messages.create(
            model=self._model,
            max_tokens=400,
            system=_SYSTEM,
            messages=[{"role": "user", "content": prompt}],
        )
        parts = [b.text for b in resp.content if getattr(b, "type", None) == "text"]
        return "".join(parts).strip()
