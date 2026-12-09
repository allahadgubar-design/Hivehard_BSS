"""Structured, secret-safe logging.

* JSON line formatter for files.
* Automatic redaction of secrets in messages, args and ``extra`` fields.
* An in-memory ring buffer so the GUI can show recent lines without tailing a file.
* Optional bus handler that emits :class:`LogLine` events for live panels.
"""
from __future__ import annotations

import json
import logging
import logging.handlers
import threading
from collections import deque
from pathlib import Path
from typing import Any, Deque, Optional

from ..core.events import LogLine
from ..core.event_bus import EventBus
from ..safety.redaction import redact_structured
from ..safety.redaction import REDACTED

_RING_SIZE = 1000


class RedactingJsonFormatter(logging.Formatter):
    def __init__(self, redact: bool = True) -> None:
        super().__init__()
        self.redact = redact

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        extra = getattr(record, "extra_fields", None)
        if isinstance(extra, dict):
            payload["data"] = extra
        if self.redact:
            payload = redact_structured(payload)
        return json.dumps(payload, ensure_ascii=False, default=str)


class RingBufferHandler(logging.Handler):
    def __init__(self, maxlen: int = _RING_SIZE) -> None:
        super().__init__()
        self._buffer: Deque[dict] = deque(maxlen=maxlen)
        self._lock = threading.Lock()

    def emit(self, record: logging.LogRecord) -> None:
        try:
            line = RedactingJsonFormatter(redact=True).format(record)
            with self._lock:
                self._buffer.append(json.loads(line))
        except Exception:
            self.handleError(record)

    def recent(self, n: int = 200) -> list[dict]:
        with self._lock:
            return list(self._buffer)[-n:]

    def clear(self) -> None:
        with self._lock:
            self._buffer.clear()


class BusLogHandler(logging.Handler):
    def __init__(self, bus: EventBus) -> None:
        super().__init__()
        self._bus = bus

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self._bus.emit(
                LogLine(
                    level=record.levelname,
                    logger=record.name,
                    message=record.getMessage(),
                )
            )
        except Exception:
            self.handleError(record)


_ring: Optional[RingBufferHandler] = None
_bus_handler: Optional[BusLogHandler] = None


def setup_logging(
    level: str = "INFO",
    *,
    redact: bool = True,
    log_dir: str = "logs",
    bus: Optional[EventBus] = None,
) -> RingBufferHandler:
    """Configure the root logger once and return the ring buffer handler."""
    global _ring, _bus_handler
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    # Avoid duplicate handlers on repeated setup.
    if _ring is not None:
        return _ring

    fmt = RedactingJsonFormatter(redact=redact)

    Path(log_dir).mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(Path(log_dir) / "hivemind_next.log", encoding="utf-8")
    file_handler.setFormatter(fmt)
    root.addHandler(file_handler)

    console = logging.StreamHandler()
    console.setFormatter(fmt)
    root.addHandler(console)

    _ring = RingBufferHandler()
    _ring.setFormatter(fmt)
    root.addHandler(_ring)

    if bus is not None:
        _bus_handler = BusLogHandler(bus)
        _bus_handler.setFormatter(fmt)
        root.addHandler(_bus_handler)

    logging.getLogger("hivemind_next").info(
        "logging_initialized", extra={"extra_fields": {"level": level, "redact": redact}}
    )
    return _ring


def get_ring() -> RingBufferHandler:
    if _ring is None:
        return setup_logging()
    return _ring


def clear_ring() -> None:
    """Forget buffered log lines (used by the delete-local-history control)."""
    if _ring is not None:
        _ring.clear()
