"""Panic / emergency stop.

A single, process-wide flag with higher priority than the AI, the planner and
any plugin. The F12 hotkey, the GUI Stop button, a remote command and the
input watchdog all funnel into :meth:`EmergencyStop.trigger`, which additionally
fires any registered *release* callbacks (so held keys/buttons are freed even
if the normal control path is wedged).
"""
from __future__ import annotations

import logging
import threading
from datetime import datetime
from typing import Callable, List, Optional

from ..core.types import utcnow

logger = logging.getLogger("hivemind_next.safety")


class EmergencyStop:
    def __init__(self) -> None:
        self._event = threading.Event()
        self._callbacks: List[Callable[[], None]] = []
        self._lock = threading.Lock()
        self._source: Optional[str] = None
        self._triggered_at: Optional[datetime] = None

    def trigger(self, source: str = "unknown") -> None:
        with self._lock:
            if self._event.is_set():
                return
            self._event.set()
            self._source = source
            self._triggered_at = utcnow()
            callbacks = list(self._callbacks)
        logger.critical("emergency_stop_triggered", extra={"extra_fields": {"source": source}})
        for cb in callbacks:
            try:
                cb()
            except Exception:  # a failing callback must not block the stop
                logger.exception("emergency_stop_release_callback_failed")

    def register_release_callback(self, cb: Callable[[], None]) -> Callable[[], None]:
        with self._lock:
            self._callbacks.append(cb)

        def unregister() -> None:
            with self._lock:
                try:
                    self._callbacks.remove(cb)
                except ValueError:
                    pass

        return unregister

    def clear(self) -> None:
        with self._lock:
            self._event.clear()
            self._source = None
            self._triggered_at = None

    def is_set(self) -> bool:
        return self._event.is_set()

    @property
    def source(self) -> Optional[str]:
        return self._source
