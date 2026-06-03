"""SNS client factory."""
from __future__ import annotations

from ..config import Config
from .base import SNSClient
from .mock import MockSNSClient


def build_sns_client(config: Config) -> SNSClient:
    provider = config.sns_provider
    if provider == "mock":
        return MockSNSClient()
    if provider == "x":
        from .x_client import XClient

        return XClient(config)
    raise ValueError(f"Unknown SNS provider: {provider!r}")


__all__ = ["SNSClient", "MockSNSClient", "build_sns_client"]
