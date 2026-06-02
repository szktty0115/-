"""JSON-file persistence for the post/metrics history.

History survives across runs so the improver keeps learning from every loop the
account has ever done, not just the current session.
"""
from __future__ import annotations

import json
import os
from typing import Iterable

from .models import Record


class HistoryStore:
    def __init__(self, path: str):
        self.path = path

    def load(self) -> list[Record]:
        if not os.path.exists(self.path):
            return []
        with open(self.path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
        return [Record.from_dict(d) for d in raw]

    def save(self, records: Iterable[Record]) -> None:
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        data = [r.to_dict() for r in records]
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)

    def append(self, record: Record) -> list[Record]:
        records = self.load()
        records.append(record)
        self.save(records)
        return records
