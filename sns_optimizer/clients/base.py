"""SNS client interface: publish a post, then read its metrics."""
from __future__ import annotations

from abc import ABC, abstractmethod

from ..models import Metrics, Post


class SNSClient(ABC):
    """Abstract SNS backend. Implementations: MockSNSClient, XClient."""

    name: str = "base"

    @abstractmethod
    def publish(self, text: str, iteration: int = 0) -> Post:
        """Publish ``text`` and return the created Post (with a real id)."""

    @abstractmethod
    def fetch_metrics(self, post: Post) -> Metrics:
        """Read engagement/impression metrics for a previously published post."""
