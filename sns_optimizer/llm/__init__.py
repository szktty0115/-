"""Improver factory."""
from __future__ import annotations

from ..config import Config
from .base import Improver
from .mock import MockImprover


def build_improver(config: Config) -> Improver:
    provider = config.llm_provider
    if provider == "mock":
        return MockImprover()
    if provider == "claude":
        from .claude import ClaudeImprover

        return ClaudeImprover(config)
    raise ValueError(f"Unknown LLM provider: {provider!r}")


__all__ = ["Improver", "MockImprover", "build_improver"]
