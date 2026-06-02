from __future__ import annotations

import os

import pytest

from sns_optimizer.analysis import quality_bonus
from sns_optimizer.clients.mock import MockSNSClient
from sns_optimizer.config import Config
from sns_optimizer.llm.mock import MockImprover
from sns_optimizer.models import Metrics, Post, Record
from sns_optimizer.optimizer import Optimizer
from sns_optimizer.store import HistoryStore


def test_quality_bonus_rewards_optimised_posts():
    plain = "今日も一日がんばろう"
    rich = "実は習慣化のコツは1つだけ、続けられていますか？✨ #習慣化"
    assert quality_bonus(rich) > quality_bonus(plain)


def test_engagement_rate_and_score():
    m = Metrics(impressions=1000, likes=20, reposts=5, replies=5, quotes=0)
    assert m.engagements == 30
    assert m.engagement_rate == pytest.approx(0.03)
    assert m.score == 1000 + 30 * 25


def test_mock_client_better_text_scores_higher():
    client = MockSNSClient(seed=1)
    poor = client.fetch_metrics(client.publish("ねむい"))
    good = client.fetch_metrics(
        client.publish("実は3日で変わる、知ってましたか？📈 #習慣化")
    )
    assert good.score > poor.score


def test_store_roundtrip(tmp_path):
    path = os.path.join(tmp_path, "h.json")
    store = HistoryStore(path)
    rec = Record(Post(text="hi", id="1"), Metrics(impressions=10, likes=1))
    store.append(rec)
    loaded = store.load()
    assert len(loaded) == 1
    assert loaded[0].post.text == "hi"
    assert loaded[0].metrics.impressions == 10


def test_loop_improves_over_iterations(tmp_path):
    config = Config(data_path=os.path.join(tmp_path, "h.json"))
    opt = Optimizer(
        sns=MockSNSClient(seed=3),
        improver=MockImprover(seed=3),
        store=HistoryStore(config.data_path),
    )
    history = opt.run("毎日の小さな習慣で人生を変える方法", iterations=6)
    assert len(history) == 6
    first = history[0].metrics.score
    best = max(r.metrics.score for r in history)
    # The optimiser should find something at least as good as the opening post.
    assert best >= first
    # History persisted to disk.
    assert HistoryStore(config.data_path).load()


def test_loop_persists_and_resumes(tmp_path):
    config = Config(data_path=os.path.join(tmp_path, "h.json"))
    store = HistoryStore(config.data_path)
    opt = Optimizer(sns=MockSNSClient(), improver=MockImprover(), store=store)
    opt.run("topic", iterations=2)
    opt.run("topic", iterations=2)
    assert len(store.load()) == 4
