"""Improver interface: turn past performance into the next, better post."""
from __future__ import annotations

from abc import ABC, abstractmethod

from ..models import Record


class Improver(ABC):
    """Generates the next post ("改善") from the topic and history so far."""

    name: str = "base"

    @abstractmethod
    def generate(self, topic: str, history: list[Record]) -> str:
        """Return the text for the next post to publish.

        ``history`` is ordered oldest→newest and may be empty on the first turn.
        """
