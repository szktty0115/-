"""Lightweight text-feature analysis shared by the mock SNS scorer, the mock
improver, and the human-readable report.

These features approximate "what tends to make a short social post perform":
a hook, a question, concrete numbers, a few hashtags, an emoji or two, and a
readable length. They are heuristics, not truth — when a real LLM + real SNS
API are plugged in, the genuine metrics drive the loop instead.
"""
from __future__ import annotations

import re

# A few attention-grabbing opener words in JP/EN.
HOOK_WORDS = (
    "実は", "知ってましたか", "ほとんどの人", "3つの", "なぜ", "たった",
    "secret", "how to", "stop", "why", "the truth",
)

_EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF]"
)
_NUMBER_RE = re.compile(r"\d")
_HASHTAG_RE = re.compile(r"#\S+")


def extract_features(text: str) -> dict[str, float]:
    """Return a dict of normalised, mostly-boolean content features."""
    lowered = text.lower()
    hashtags = len(_HASHTAG_RE.findall(text))
    return {
        "length": float(len(text)),
        "hashtags": float(hashtags),
        "has_emoji": float(bool(_EMOJI_RE.search(text))),
        "has_question": float("?" in text or "？" in text),
        "has_number": float(bool(_NUMBER_RE.search(text))),
        "has_hook": float(any(w in lowered for w in HOOK_WORDS)),
        "line_breaks": float(text.count("\n")),
    }


def quality_bonus(text: str) -> float:
    """A bounded [0, 1] heuristic for how 'optimised' a post looks.

    Used by the mock SNS client so the demo loop shows a believable upward
    trend, and by the mock improver to know what to push toward.
    """
    f = extract_features(text)
    bonus = 0.0
    if f["has_hook"]:
        bonus += 0.25
    if f["has_question"]:
        bonus += 0.15
    if f["has_number"]:
        bonus += 0.15
    if 1 <= f["hashtags"] <= 3:
        bonus += 0.20
    elif f["hashtags"] > 3:  # hashtag spam reads as noise
        bonus -= 0.10
    if f["has_emoji"]:
        bonus += 0.10
    if 60 <= f["length"] <= 220:  # readable length for a short post
        bonus += 0.15
    elif f["length"] > 260:
        bonus -= 0.10
    return max(0.0, min(1.0, bonus))
