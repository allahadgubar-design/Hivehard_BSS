"""Permission model.

The set of actions and routes the operator has explicitly allowed. Used by the
Safety Gate so that the AI/planner can never escalate beyond what the user
authorized in Settings.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Set

from ..core.config import SafetySettings
from ..core.types import ActionKind


@dataclass
class PermissionSet:
    allowed_action_kinds: Set[str] = field(default_factory=set)
    allowed_routes: Set[str] = field(default_factory=set)
    confirm_irreversible_actions: bool = True
    max_session_minutes: int = 0  # 0 = unlimited

    @classmethod
    def from_config(cls, safety: SafetySettings) -> "PermissionSet":
        return cls(
            allowed_action_kinds={k.upper() for k in safety.allowed_action_kinds},
            allowed_routes={r for r in safety.allowed_routes},
            confirm_irreversible_actions=safety.confirm_irreversible_actions,
            max_session_minutes=safety.max_session_minutes,
        )

    def allows_action_kind(self, kind: ActionKind | str) -> bool:
        # ``str(ActionKind.MOVE)`` is "ActionKind.MOVE" on some Python versions,
        # so normalise enums through ``.value``.
        value = kind.value if isinstance(kind, ActionKind) else str(kind)
        return value.upper() in self.allowed_action_kinds

    def allows_route(self, route_id: str) -> bool:
        return route_id in self.allowed_routes

    def requires_confirmation(self, kind: ActionKind | str, *, irreversible: bool) -> bool:
        if not irreversible:
            return False
        return self.confirm_irreversible_actions
