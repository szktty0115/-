"""Environment-driven configuration.

Everything has a sensible default so the loop runs out of the box with the
mock providers. Set the relevant env vars to switch to real APIs.
"""
from __future__ import annotations

import os
from dataclasses import dataclass


def _env(name: str, default: str | None = None) -> str | None:
    val = os.environ.get(name)
    return val if val not in (None, "") else default


@dataclass
class Config:
    # Providers: "mock" (default, no keys needed) or "x" / "claude".
    sns_provider: str = "mock"
    llm_provider: str = "mock"

    # Loop behaviour.
    iterations: int = 5
    seed_topic: str = "毎日の小さな習慣で人生を変える方法"
    check_delay_seconds: float = 0.0  # wait between posting and reading metrics
    data_path: str = "data/history.json"

    # LLM (Claude) settings.
    claude_model: str = "claude-sonnet-4-6"
    anthropic_api_key: str | None = None

    # X / Twitter credentials (OAuth 1.0a user context, needed to post & to
    # read non-public impression metrics on your own tweets).
    x_api_key: str | None = None
    x_api_secret: str | None = None
    x_access_token: str | None = None
    x_access_secret: str | None = None
    x_bearer_token: str | None = None

    @classmethod
    def from_env(cls) -> "Config":
        c = cls()
        c.sns_provider = _env("SNS_PROVIDER", c.sns_provider)
        c.llm_provider = _env("LLM_PROVIDER", c.llm_provider)
        c.data_path = _env("DATA_PATH", c.data_path)
        c.claude_model = _env("CLAUDE_MODEL", c.claude_model)
        c.anthropic_api_key = _env("ANTHROPIC_API_KEY")
        c.x_api_key = _env("X_API_KEY")
        c.x_api_secret = _env("X_API_SECRET")
        c.x_access_token = _env("X_ACCESS_TOKEN")
        c.x_access_secret = _env("X_ACCESS_SECRET")
        c.x_bearer_token = _env("X_BEARER_TOKEN")
        delay = _env("CHECK_DELAY_SECONDS")
        if delay is not None:
            c.check_delay_seconds = float(delay)
        # Auto-upgrade providers when real credentials are present and the
        # caller did not explicitly opt into mock.
        if c.sns_provider == "mock" and c.x_access_token and _env("SNS_PROVIDER") is None:
            c.sns_provider = "x"
        if c.llm_provider == "mock" and c.anthropic_api_key and _env("LLM_PROVIDER") is None:
            c.llm_provider = "claude"
        return c
