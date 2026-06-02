"""In-memory SNS backend for demos and tests.

It fabricates impressions/engagements as a function of the post's content
features plus seeded noise, so the optimisation loop has a real (if synthetic)
signal to climb. Better-written posts genuinely score higher here, which lets
the end-to-end loop demonstrate improvement without any network access.
"""
from __future__ import annotations

import random

from ..analysis import quality_bonus
from ..models import Metrics, Post


class MockSNSClient:
    name = "mock"

    def __init__(self, seed: int | None = 42, base_impressions: int = 800):
        self._rng = random.Random(seed)
        self._base = base_impressions
        self._counter = 0
        self._published: dict[str, str] = {}

    def publish(self, text: str, iteration: int = 0) -> Post:
        self._counter += 1
        post_id = f"mock-{self._counter:04d}"
        self._published[post_id] = text
        return Post(text=text, id=post_id, iteration=iteration)

    def fetch_metrics(self, post: Post) -> Metrics:
        text = self._published.get(post.id, post.text)
        bonus = quality_bonus(text)  # 0..1

        # Impressions: base reach amplified by content quality + noise.
        noise = self._rng.uniform(0.75, 1.25)
        impressions = int(self._base * (1.0 + 1.8 * bonus) * noise)

        # Engagement rate climbs with quality; convert into discrete actions.
        eng_rate = (0.015 + 0.06 * bonus) * self._rng.uniform(0.8, 1.2)
        engagements = max(0, int(impressions * eng_rate))

        # Split engagements across the action types (likes dominate).
        likes = int(engagements * 0.7)
        reposts = int(engagements * 0.15)
        replies = int(engagements * 0.1)
        quotes = max(0, engagements - likes - reposts - replies)
        return Metrics(
            impressions=impressions,
            likes=likes,
            reposts=reposts,
            replies=replies,
            quotes=quotes,
        )
