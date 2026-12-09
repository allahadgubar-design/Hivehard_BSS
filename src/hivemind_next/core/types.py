"""Core data contracts shared across Hivemind Next.

Every value that crosses a module boundary is a typed, explicitly serialisable
dataclass so that Replay, the database and the network adapters all speak the
same language. ``None`` is used deliberately to mean "could not be observed"
(e.g. ``backpack_fill=None``) and must never be silently coerced to ``0``/``False``.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4

import numpy as np


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso(ts: Optional[datetime]) -> Optional[str]:
    return ts.isoformat() if ts else None


def from_iso(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


class ActionKind(str, Enum):
    MOVE = "MOVE"
    PRESS = "PRESS"
    RELEASE = "RELEASE"
    WAIT = "WAIT"
    STOP = "STOP"


@dataclass
class Point2D:
    x: float
    y: float

    def as_tuple(self) -> Tuple[float, float]:
        return (self.x, self.y)

    def to_dict(self) -> Dict[str, float]:
        return {"x": self.x, "y": self.y}

    @classmethod
    def from_dict(cls, d: Dict[str, float]) -> "Point2D":
        return cls(x=float(d["x"]), y=float(d["y"]))


@dataclass
class Frame:
    frame_id: str
    captured_at: datetime
    width: int
    height: int
    dpi_scale: float
    source_window_id: str
    is_focused: bool = True
    stale: bool = False
    image: Optional[np.ndarray] = None  # excluded from serialisation

    @staticmethod
    def new(
        width: int,
        height: int,
        dpi_scale: float = 1.0,
        source_window_id: str = "",
        is_focused: bool = True,
        image: Optional[np.ndarray] = None,
    ) -> "Frame":
        return Frame(
            frame_id=str(uuid4()),
            captured_at=utcnow(),
            width=width,
            height=height,
            dpi_scale=dpi_scale,
            source_window_id=source_window_id,
            is_focused=is_focused,
            stale=False,
            image=image,
        )

    def age_ms(self, now: Optional[datetime] = None) -> float:
        now = now or utcnow()
        return (now - self.captured_at).total_seconds() * 1000.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "frame_id": self.frame_id,
            "captured_at": iso(self.captured_at),
            "width": self.width,
            "height": self.height,
            "dpi_scale": self.dpi_scale,
            "source_window_id": self.source_window_id,
            "is_focused": self.is_focused,
            "stale": self.stale,
            "has_image": self.image is not None,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Frame":
        return cls(
            frame_id=d["frame_id"],
            captured_at=from_iso(d["captured_at"]),
            width=int(d["width"]),
            height=int(d["height"]),
            dpi_scale=float(d.get("dpi_scale", 1.0)),
            source_window_id=d.get("source_window_id", ""),
            is_focused=bool(d.get("is_focused", True)),
            stale=bool(d.get("stale", False)),
            image=None,
        )


@dataclass
class Detection:
    label: str
    bbox: Tuple[float, float, float, float]  # x1, y1, x2, y2
    confidence: float
    source: str  # template | ocr | onnx | synthetic
    frame_id: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "label": self.label,
            "bbox": list(self.bbox),
            "confidence": self.confidence,
            "source": self.source,
            "frame_id": self.frame_id,
            "extra": self.extra,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Detection":
        return cls(
            label=d["label"],
            bbox=tuple(d["bbox"]),
            confidence=float(d["confidence"]),
            source=d["source"],
            frame_id=d.get("frame_id", ""),
            extra=d.get("extra", {}),
        )


@dataclass
class TokenCandidate:
    class_name: str
    confidence: float
    screen_position: Tuple[float, float]
    estimated_value: float = 1.0
    detour_time_seconds: float = 0.0
    pickup_probability: float = 1.0
    expires_in_seconds: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "class_name": self.class_name,
            "confidence": self.confidence,
            "screen_position": list(self.screen_position),
            "estimated_value": self.estimated_value,
            "detour_time_seconds": self.detour_time_seconds,
            "pickup_probability": self.pickup_probability,
            "expires_in_seconds": self.expires_in_seconds,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "TokenCandidate":
        return cls(**d)


@dataclass
class StateWarning:
    code: str
    message: str
    severity: str = "info"  # info | warning | critical

    def to_dict(self) -> Dict[str, Any]:
        return {"code": self.code, "message": self.message, "severity": self.severity}

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "StateWarning":
        return cls(d["code"], d["message"], d.get("severity", "info"))


@dataclass
class GameState:
    observed_at: datetime
    confidence: float
    player_position: Optional[Point2D] = None
    current_field: Optional[str] = None
    backpack_fill: Optional[float] = None  # None=unknown, 0.0=empty, 1.0=full
    honey_estimate: Optional[int] = None
    at_hive: Optional[bool] = None
    disconnected: bool = False
    dialog_open: bool = False
    detected_tokens: List[TokenCandidate] = field(default_factory=list)
    warnings: List[StateWarning] = field(default_factory=list)
    raw_detections: List[Detection] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "observed_at": iso(self.observed_at),
            "confidence": self.confidence,
            "player_position": self.player_position.to_dict() if self.player_position else None,
            "current_field": self.current_field,
            "backpack_fill": self.backpack_fill,
            "honey_estimate": self.honey_estimate,
            "at_hive": self.at_hive,
            "disconnected": self.disconnected,
            "dialog_open": self.dialog_open,
            "detected_tokens": [t.to_dict() for t in self.detected_tokens],
            "warnings": [w.to_dict() for w in self.warnings],
            "raw_detections": [d.to_dict() for d in self.raw_detections],
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "GameState":
        return cls(
            observed_at=from_iso(d["observed_at"]),
            confidence=float(d["confidence"]),
            player_position=Point2D.from_dict(d["player_position"]) if d.get("player_position") else None,
            current_field=d.get("current_field"),
            backpack_fill=d.get("backpack_fill"),
            honey_estimate=d.get("honey_estimate"),
            at_hive=d.get("at_hive"),
            disconnected=bool(d.get("disconnected", False)),
            dialog_open=bool(d.get("dialog_open", False)),
            detected_tokens=[TokenCandidate.from_dict(t) for t in d.get("detected_tokens", [])],
            warnings=[StateWarning.from_dict(w) for w in d.get("warnings", [])],
            raw_detections=[Detection.from_dict(x) for x in d.get("raw_detections", [])],
        )


@dataclass
class Action:
    action_id: str
    kind: ActionKind
    parameters: Dict[str, Any]
    requested_by: str
    reason: str
    created_at: datetime
    expires_at: datetime
    max_duration_ms: int = 1200

    @staticmethod
    def new(
        kind: ActionKind,
        parameters: Dict[str, Any],
        requested_by: str,
        reason: str,
        max_duration_ms: int = 1200,
        ttl_ms: int = 2000,
    ) -> "Action":
        now = utcnow()
        return Action(
            action_id=str(uuid4()),
            kind=kind,
            parameters=dict(parameters),
            requested_by=requested_by,
            reason=reason,
            created_at=now,
            expires_at=now + timedelta(milliseconds=ttl_ms),
            max_duration_ms=max_duration_ms,
        )

    def is_expired(self, now: Optional[datetime] = None) -> bool:
        now = now or utcnow()
        return now >= self.expires_at

    # --- typed constructors used by the planner / FSM ---
    @staticmethod
    def stop(requested_by: str = "system", reason: str = "emergency_stop") -> "Action":
        return Action.new(ActionKind.STOP, {}, requested_by, reason)

    @staticmethod
    def release(requested_by: str = "planner", reason: str = "release_inputs") -> "Action":
        return Action.new(ActionKind.RELEASE, {}, requested_by, reason)

    @staticmethod
    def move(
        route_id: str,
        keys: tuple = ("W",),
        max_duration_ms: int = 700,
        requested_by: str = "planner",
        reason: str = "move_along_route",
    ) -> "Action":
        return Action.new(
            ActionKind.MOVE,
            {"route_id": route_id, "keys": list(keys)},
            requested_by,
            reason,
            max_duration_ms=max_duration_ms,
        )

    @staticmethod
    def wait(duration_ms: int = 100, reason: str = "settle", requested_by: str = "planner") -> "Action":
        return Action.new(ActionKind.WAIT, {"duration_ms": duration_ms}, requested_by, reason)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "action_id": self.action_id,
            "kind": self.kind.value,
            "parameters": self.parameters,
            "requested_by": self.requested_by,
            "reason": self.reason,
            "created_at": iso(self.created_at),
            "expires_at": iso(self.expires_at),
            "max_duration_ms": self.max_duration_ms,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Action":
        return cls(
            action_id=d["action_id"],
            kind=ActionKind(d["kind"]),
            parameters=d["parameters"],
            requested_by=d["requested_by"],
            reason=d["reason"],
            created_at=from_iso(d["created_at"]),
            expires_at=from_iso(d["expires_at"]),
            max_duration_ms=int(d["max_duration_ms"]),
        )


@dataclass
class ActionDecision:
    allowed: bool
    approved_action: Optional[Action] = None
    reason: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "allowed": self.allowed,
            "approved_action": self.approved_action.to_dict() if self.approved_action else None,
            "reason": self.reason,
        }


@dataclass
class Observation:
    """Output of the vision pipeline for a single frame."""

    frame_id: str
    detected: List[Detection] = field(default_factory=list)
    ocr_text: Dict[str, str] = field(default_factory=dict)
    anchors: Dict[str, Any] = field(default_factory=dict)
    tokens: List[TokenCandidate] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "frame_id": self.frame_id,
            "detected": [d.to_dict() for d in self.detected],
            "ocr_text": self.ocr_text,
            "anchors": self.anchors,
            "tokens": [t.to_dict() for t in self.tokens],
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Observation":
        return cls(
            frame_id=d["frame_id"],
            detected=[Detection.from_dict(x) for x in d.get("detected", [])],
            ocr_text=d.get("ocr_text", {}),
            anchors=d.get("anchors", {}),
            tokens=[TokenCandidate.from_dict(t) for t in d.get("tokens", [])],
            notes=d.get("notes", []),
        )
