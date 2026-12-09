"""Domain events emitted on the :class:`EventBus`."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from .types import Action, Frame, GameState, Observation


@dataclass
class Event:
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    meta: Dict[str, Any] = field(default_factory=dict)


@dataclass
class LifecycleEvent(Event):
    phase: str = ""  # starting | started | stopping | stopped | error
    detail: str = ""


@dataclass
class WindowEvent(Event):
    window_title: str = ""
    hwnd: int = 0
    focused: bool = False
    detail: str = ""


@dataclass
class FrameCaptured(Event):
    frame: Optional[Frame] = None


@dataclass
class ObservationProduced(Event):
    observation: Optional[Observation] = None


@dataclass
class StateUpdated(Event):
    state: Optional[GameState] = None
    previous_confidence: float = 0.0


@dataclass
class PlanProduced(Event):
    proposed_action: Optional[Action] = None
    state_name: str = ""


@dataclass
class ActionRejected(Event):
    action: Optional[Action] = None
    reason: str = ""


@dataclass
class ActionExecuted(Event):
    action: Optional[Action] = None
    success: bool = True
    detail: str = ""


@dataclass
class EmergencyStopEvent(Event):
    source: str = "unknown"  # f12 | gui | api | watchdog


@dataclass
class DiagnosticsEvent(Event):
    key: str = ""
    value: Any = None


@dataclass
class LogLine(Event):
    level: str = ""
    logger: str = ""
    message: str = ""
    record: Dict[str, Any] = field(default_factory=dict)
