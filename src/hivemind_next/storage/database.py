"""SQLite storage with migrations and typed repositories.

WAL + foreign keys are enabled. No secrets are ever written here (see the
redaction layer). The database is the single source of truth for sessions,
observations, actions, routes, metrics and model-run metadata.
"""
from __future__ import annotations

import logging
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

logger = logging.getLogger("hivemind_next.storage")

INIT_SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, started_at TEXT NOT NULL, ended_at TEXT, status TEXT NOT NULL DEFAULT 'running', profile_id TEXT);
CREATE TABLE IF NOT EXISTS observations (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE, timestamp TEXT NOT NULL, state_json TEXT NOT NULL, confidence REAL NOT NULL);
CREATE TABLE IF NOT EXISTS actions (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE, timestamp TEXT NOT NULL, kind TEXT NOT NULL, status TEXT NOT NULL, reason TEXT);
CREATE TABLE IF NOT EXISTS routes (id TEXT PRIMARY KEY, name TEXT NOT NULL, map_profile TEXT NOT NULL, route_json TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS route_metrics (route_id TEXT PRIMARY KEY REFERENCES routes(id) ON DELETE CASCADE, sample_count INTEGER NOT NULL DEFAULT 0, success_rate REAL NOT NULL DEFAULT 0.0, avg_duration REAL NOT NULL DEFAULT 0.0);
CREATE TABLE IF NOT EXISTS metrics (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT REFERENCES sessions(id) ON DELETE CASCADE, timestamp TEXT NOT NULL, metric_name TEXT NOT NULL, value REAL NOT NULL);
CREATE TABLE IF NOT EXISTS model_runs (id INTEGER PRIMARY KEY AUTOINCREMENT, provider TEXT NOT NULL, model TEXT, task TEXT, latency_ms REAL, status TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS experiments (id TEXT PRIMARY KEY, strategy_version TEXT NOT NULL, parameters_json TEXT NOT NULL, result_json TEXT);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value_json TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_obs_session ON observations(session_id);
CREATE INDEX IF NOT EXISTS idx_actions_session ON actions(session_id);
CREATE INDEX IF NOT EXISTS idx_metrics_session ON metrics(session_id);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, path: str = "data/hivemind_next.db") -> None:
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA foreign_keys=ON;")
        self.init()

    @contextmanager
    def connect(self):
        with self._lock:
            yield self._conn

    def init(self) -> None:
        with self._lock:
            self._conn.executescript(INIT_SCHEMA)
            cur = self._conn.execute("SELECT version FROM schema_migrations WHERE version=1")
            if cur.fetchone() is None:
                self._conn.execute(
                    "INSERT INTO schema_migrations(version, applied_at) VALUES (1, ?)", (_now(),)
                )
            self._conn.commit()

    # --- sessions ---
    def insert_session(self, session_id: str, profile_id: Optional[str] = None) -> None:
        with self.connect() as c:
            c.execute(
                "INSERT OR IGNORE INTO sessions(id, started_at, status, profile_id) VALUES (?,?,?,?)",
                (session_id, _now(), "running", profile_id),
            )
            c.commit()

    def end_session(self, session_id: str, status: str = "stopped") -> None:
        with self.connect() as c:
            c.execute("UPDATE sessions SET ended_at=?, status=? WHERE id=?", (_now(), status, session_id))
            c.commit()

    # --- observations / actions / metrics ---
    def insert_observation(self, session_id: str, state_json: str, confidence: float) -> None:
        with self.connect() as c:
            c.execute(
                "INSERT INTO observations(session_id, timestamp, state_json, confidence) VALUES (?,?,?,?)",
                (session_id, _now(), state_json, confidence),
            )
            c.commit()

    def insert_action(self, session_id: str, kind: str, status: str, reason: str = "") -> None:
        with self.connect() as c:
            c.execute(
                "INSERT INTO actions(session_id, timestamp, kind, status, reason) VALUES (?,?,?,?,?)",
                (session_id, _now(), kind, status, reason),
            )
            c.commit()

    def insert_metric(self, session_id: str, name: str, value: float) -> None:
        with self.connect() as c:
            c.execute(
                "INSERT INTO metrics(session_id, timestamp, metric_name, value) VALUES (?,?,?,?)",
                (session_id, _now(), name, value),
            )
            c.commit()

    def insert_model_run(self, provider: str, model: Optional[str], task: str, latency_ms: float, status: str) -> None:
        with self.connect() as c:
            c.execute(
                "INSERT INTO model_runs(provider, model, task, latency_ms, status) VALUES (?,?,?,?,?)",
                (provider, model, task, latency_ms, status),
            )
            c.commit()

    # --- settings ---
    def save_setting(self, key: str, value_json: str) -> None:
        with self.connect() as c:
            c.execute(
                "INSERT INTO settings(key, value_json, updated_at) VALUES (?,?,?) "
                "ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json, updated_at=excluded.updated_at",
                (key, value_json, _now()),
            )
            c.commit()

    def get_setting(self, key: str) -> Optional[str]:
        with self.connect() as c:
            row = c.execute("SELECT value_json FROM settings WHERE key=?", (key,)).fetchone()
            return row["value_json"] if row else None

    # --- routes ---
    def upsert_route(self, route_id: str, name: str, map_profile: str, route_json: str, version: int = 1) -> None:
        with self.connect() as c:
            c.execute(
                "INSERT INTO routes(id, name, map_profile, route_json, version) VALUES (?,?,?,?,?) "
                "ON CONFLICT(id) DO UPDATE SET name=excluded.name, map_profile=excluded.map_profile, "
                "route_json=excluded.route_json, version=excluded.version",
                (route_id, name, map_profile, route_json, version),
            )
            c.commit()

    def get_route(self, route_id: str) -> Optional[Dict[str, Any]]:
        with self.connect() as c:
            row = c.execute("SELECT * FROM routes WHERE id=?", (route_id,)).fetchone()
            return dict(row) if row else None

    def list_routes(self) -> List[Dict[str, Any]]:
        with self.connect() as c:
            return [dict(r) for r in c.execute("SELECT * FROM routes").fetchall()]

    # --- read helpers (statistics, GUI, diagnostics) ---
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        with self.connect() as c:
            row = c.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
            return dict(row) if row else None

    def list_observations(self, session_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        with self.connect() as c:
            rows = c.execute(
                "SELECT * FROM observations WHERE session_id=? ORDER BY id DESC LIMIT ?",
                (session_id, int(limit)),
            ).fetchall()
            return [dict(r) for r in reversed(rows)]

    def list_actions(self, session_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        with self.connect() as c:
            rows = c.execute(
                "SELECT * FROM actions WHERE session_id=? ORDER BY id DESC LIMIT ?",
                (session_id, int(limit)),
            ).fetchall()
            return [dict(r) for r in reversed(rows)]

    def list_metrics(
        self,
        session_id: Optional[str] = None,
        name: Optional[str] = None,
        limit: int = 1000,
    ) -> List[Dict[str, Any]]:
        with self.connect() as c:
            sql = "SELECT * FROM metrics WHERE 1=1"
            params: List[Any] = []
            if session_id:
                sql += " AND session_id=?"
                params.append(session_id)
            if name:
                sql += " AND metric_name=?"
                params.append(name)
            sql += " ORDER BY id DESC LIMIT ?"
            params.append(int(limit))
            rows = c.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in reversed(rows)]

    def clear_history(self) -> None:
        """Delete sessions, observations, actions, metrics and model-run history.

        Routes and settings are preserved: they are user configuration, not
        history. This is the storage half of the privacy "delete local history"
        control.
        """
        with self.connect() as c:
            for table in ("sessions", "observations", "actions", "metrics", "model_runs", "experiments"):
                c.execute(f"DELETE FROM {table}")
            c.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()
