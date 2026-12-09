"""Typed key/value store backed by the settings table.

Used for runtime preferences that are not part of the validated ``AppConfig``
(e.g. last-used calibration profile, experimental toggles). Secrets must never be
stored here.
"""
from __future__ import annotations

import json
from typing import Any, Optional

from .database import Database


class SettingsStore:
    def __init__(self, db: Database) -> None:
        self.db = db

    def set(self, key: str, value: Any) -> None:
        self.db.save_setting(key, json.dumps(value))

    def get(self, key: str, default: Any = None) -> Any:
        raw = self.db.get_setting(key)
        if raw is None:
            return default
        try:
            return json.loads(raw)
        except (ValueError, TypeError):
            return default

    def get_int(self, key: str, default: int = 0) -> int:
        v = self.get(key, default)
        return int(v) if isinstance(v, (int, float)) else default

    def get_bool(self, key: str, default: bool = False) -> bool:
        return bool(self.get(key, default))
