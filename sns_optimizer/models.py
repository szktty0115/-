"""Core data models for the post → impression → improve → loop pipeline."""
from __future__ import annotations

import time
from dataclasses import dataclass, field, asdict
from typing import Any


@dataclass
class Post:
    """A single piece of content published to an SNS."""

    text: str
    id: str = ""
    iteration: int = 0
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Post":
        return cls(**d)


@dataclass
class Metrics:
    """Engagement metrics ("インプチェック") for a published post."""

    impressions: int = 0
    likes: int = 0
    reposts: int = 0
    replies: int = 0
    quotes: int = 0
    fetched_at: float = field(default_factory=time.time)

    @property
    def engagements(self) -> int:
        return self.likes + self.reposts + self.replies + self.quotes

    @property
    def engagement_rate(self) -> float:
        """Engagements per impression. 0 when there are no impressions."""
        if self.impressions <= 0:
            return 0.0
        return self.engagements / self.impressions

    @property
    def score(self) -> float:
        """Single optimisation target combining reach and engagement.

        Reach (impressions) matters, but a post that gets people to react is
        worth more per view, so engagements are weighted heavily.
        """
        return self.impressions + self.engagements * 25

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Metrics":
        return cls(**d)


@dataclass
class Record:
    """One full turn of the loop: what we posted and how it performed."""

    post: Post
    metrics: Metrics

    def to_dict(self) -> dict[str, Any]:
        return {"post": self.post.to_dict(), "metrics": self.metrics.to_dict()}

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Record":
        return cls(post=Post.from_dict(d["post"]), metrics=Metrics.from_dict(d["metrics"]))
