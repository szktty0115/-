"""The core loop: ポスト → インプチェック → 改善 → ループ.

    improve  -> generate the next post from history (改善 / first turn = seed)
    post     -> publish it                          (ポスト)
    check    -> read impressions & engagement        (インプチェック)
    record   -> persist, then loop                   (ループ)
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable

from .clients.base import SNSClient
from .config import Config
from .llm.base import Improver
from .models import Record
from .store import HistoryStore


@dataclass
class IterationResult:
    record: Record
    best_so_far: Record


# Called after each iteration so callers (CLI) can stream progress.
ProgressFn = Callable[[int, IterationResult], None]


class Optimizer:
    def __init__(
        self,
        sns: SNSClient,
        improver: Improver,
        store: HistoryStore,
        check_delay_seconds: float = 0.0,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.sns = sns
        self.improver = improver
        self.store = store
        self.check_delay_seconds = check_delay_seconds
        self._sleep = sleep

    def run_once(self, topic: str, history: list[Record]) -> Record:
        """One full turn of the loop."""
        text = self.improver.generate(topic, history)          # 改善
        post = self.sns.publish(text, iteration=len(history))  # ポスト
        if self.check_delay_seconds > 0:
            self._sleep(self.check_delay_seconds)
        metrics = self.sns.fetch_metrics(post)                 # インプチェック
        return Record(post=post, metrics=metrics)

    def run(
        self,
        topic: str,
        iterations: int,
        on_progress: ProgressFn | None = None,
    ) -> list[Record]:
        """Run the loop ``iterations`` times, persisting after each turn."""
        history = self.store.load()
        for i in range(iterations):
            record = self.run_once(topic, history)
            history.append(record)
            self.store.save(history)                           # ループ (persist)
            if on_progress is not None:
                best = max(history, key=lambda r: r.metrics.score)
                on_progress(i + 1, IterationResult(record=record, best_so_far=best))
        return history


def build_optimizer(config: Config) -> Optimizer:
    from .clients import build_sns_client
    from .llm import build_improver

    return Optimizer(
        sns=build_sns_client(config),
        improver=build_improver(config),
        store=HistoryStore(config.data_path),
        check_delay_seconds=config.check_delay_seconds,
    )
