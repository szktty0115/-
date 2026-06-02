"""Offline improver.

It learns nothing semantic, but it *does* exploit the same content features the
mock SNS client rewards. The first turn posts the raw topic as a naive baseline
("改善前"); every later turn takes the best-performing post so far, recovers its
core message, and rebuilds a fully optimised version — a hook, a question, a
concrete number, an emoji and one hashtag. That is enough for the loop to show a
clear lift over the baseline without any API.
"""
from __future__ import annotations

import random

from ..models import Record


class MockImprover:
    name = "mock"

    _HASHTAGS = ("#習慣化", "#自己改善", "#豆知識")
    _EMOJI = ("📈", "✨", "💡")

    def __init__(self, seed: int | None = 7):
        self._rng = random.Random(seed)

    def generate(self, topic: str, history: list[Record]) -> str:
        if not history:
            return topic  # naive baseline — 改善前の素のトピック
        best = max(history, key=lambda r: r.metrics.score)
        core = self._core(best.post.text) or topic
        return self._optimize(core)

    def _core(self, text: str) -> str:
        """Recover the underlying message from a previously decorated post."""
        core = text.split("\n")[0].strip()
        for tag in self._HASHTAGS:
            core = core.replace(tag, "")
        core = core.strip(" 　🔥✨💡📈?？!！、")
        if core.startswith("実は"):
            core = core[len("実は"):]
        for suffix in ("続けられていますか", "ですよね"):
            if core.endswith(suffix):
                core = core[: -len(suffix)]
        return core.strip("、 　")

    def _optimize(self, core: str) -> str:
        n = self._rng.choice((3, 5, 7))
        emoji = self._rng.choice(self._EMOJI)
        tag = self._rng.choice(self._HASHTAGS)
        return "\n".join(
            (
                f"実は{core}、続けられていますか？",
                f"まずは{n}日だけ試すのがコツ。",
                f"{emoji} {tag}",
            )
        )
