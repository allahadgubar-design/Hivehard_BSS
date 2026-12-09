"""Runtime state manager.

A single, observable snapshot of the application's runtime status (mode, engine
state, window focus, last error). UI and integrations read from here; changes are
emitted on the bus so panels update without polling internals.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from .event_bus import EventBus


@dataclass
class RuntimeState:
    mode: str = "observe"
    engine_state: str = "STOPPED"
    window_title: str = ""
    focused: bool = False
    target_present: bool = False
    last_error: Optional[str] = None
    running: bool = False
    extra: Dict[str, Any] = field(default_factory=dict)


class StateManager:
    def __init__(self, bus: EventBus) -> None:
        self.bus = bus
        self._state = RuntimeState()
        self._lock = threading.RLock()

    def get(self) -> RuntimeState:
        with self._lock:
            return RuntimeState(**self._state.__dict__)

    def update(self, **changes) -> None:
        with self._lock:
            for k, v in changes.items():
                if hasattr(self._state, k):
                    setattr(self._state, k, v)
            snapshot = RuntimeState(**self._state.__dict__)
        self.bus.emit(__import__("hivemind_next.core.events", fromlist=["DiagnosticsEvent"]).DiagnosticsEvent(
            key="runtime_state", value=snapshot.__dict__))
