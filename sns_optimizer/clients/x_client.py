"""Real X (Twitter) backend via tweepy.

Posting and reading non-public impression metrics both require OAuth 1.0a
user-context credentials for the account that owns the tweets. ``tweepy`` is
an optional dependency, imported lazily so the package works without it.
"""
from __future__ import annotations

from ..config import Config
from ..models import Metrics, Post


class XClient:
    name = "x"

    def __init__(self, config: Config):
        try:
            import tweepy  # noqa: F401
        except ImportError as exc:  # pragma: no cover - depends on extra
            raise RuntimeError(
                "The 'x' SNS provider needs tweepy. Install with: pip install '.[x]'"
            ) from exc
        import tweepy

        missing = [
            n
            for n, v in {
                "X_API_KEY": config.x_api_key,
                "X_API_SECRET": config.x_api_secret,
                "X_ACCESS_TOKEN": config.x_access_token,
                "X_ACCESS_SECRET": config.x_access_secret,
            }.items()
            if not v
        ]
        if missing:
            raise RuntimeError(f"Missing X credentials: {', '.join(missing)}")

        self._client = tweepy.Client(
            bearer_token=config.x_bearer_token,
            consumer_key=config.x_api_key,
            consumer_secret=config.x_api_secret,
            access_token=config.x_access_token,
            access_token_secret=config.x_access_secret,
        )

    def publish(self, text: str, iteration: int = 0) -> Post:
        resp = self._client.create_tweet(text=text)
        tweet_id = str(resp.data["id"])
        return Post(text=text, id=tweet_id, iteration=iteration)

    def fetch_metrics(self, post: Post) -> Metrics:
        resp = self._client.get_tweet(
            post.id,
            tweet_fields=["public_metrics", "non_public_metrics"],
        )
        data = resp.data or {}
        public = getattr(data, "public_metrics", {}) or {}
        non_public = getattr(data, "non_public_metrics", {}) or {}
        impressions = int(
            non_public.get("impression_count", public.get("impression_count", 0))
        )
        return Metrics(
            impressions=impressions,
            likes=int(public.get("like_count", 0)),
            reposts=int(public.get("retweet_count", 0)),
            replies=int(public.get("reply_count", 0)),
            quotes=int(public.get("quote_count", 0)),
        )
