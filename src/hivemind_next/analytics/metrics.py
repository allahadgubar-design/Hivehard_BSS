"""Session analytics.

Records gameplay/automation metrics to the database and computes the headline
figures the spec calls out: honey/hour, average cycle time, completed cycles,
idle time and error counts.
"""
from __future__ import annotations

import logging
from collections import defaultdict
from datetime import datetime, timezone
from typing import Dict, List, Optional

from ..core.types import utcnow
from ..storage.database import Database

logger = logging.getLogger("hivemind_next.analytics")


class MetricsCollector:
    def __init__(self, db: Database, session_id: str) -> None:
        self.db = db
        self.session_id = session_id
        self._cycle_start: Optional[datetime] = None
        self._cycles_completed = 0
        self._errors = 0
        self._gather_seconds = 0.0
        self._idle_seconds = 0.0

    def record(self, name: str, value: float) -> None:
        self.db.insert_metric(self.session_id, name, value)

    def record_cycle_start(self) -> None:
        self._cycle_start = utcnow()

    def record_cycle_complete(self) -> float:
        if self._cycle_start is None:
            return 0.0
        dur = (utcnow() - self._cycle_start).total_seconds()
        self._cycle_start = None
        self._cycles_completed += 1
        self.record("cycle_duration_s", dur)
        return dur

    def record_error(self, kind: str = "generic") -> None:
        self._errors += 1
        self.record("error", 1.0)

    def record_gather_seconds(self, seconds: float) -> None:
        self._gather_seconds += seconds
        self.record("gather_seconds", seconds)

    def summary(self) -> Dict[str, float]:
        hours = max(self._gather_seconds, 1e-6) / 3600.0
        honey_per_hour = (self._cycles_completed * 1.0) / hours if self._gather_seconds else 0.0
        return {
            "cycles_completed": float(self._cycles_completed),
            "errors": float(self._errors),
            "gather_seconds": self._gather_seconds,
            "idle_seconds": self._idle_seconds,
            "honey_per_hour_est": honey_per_hour,
        }
