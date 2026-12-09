"""Safety Gate.

Every control action — human-approved or AI-proposed — must pass through
:meth:`SafetyGate.validate` before it reaches the keyboard/mouse. The gate is the
single choke point where permissions, window focus, time limits, confidence and
the panic signal are enforced. No module except the gate approves actions.
"""
from __future__ import annotations

from typing import Optional

from ..core.config import AppConfig
from ..core.types import Action, ActionDecision, ActionKind, GameState
from .emergency_stop import EmergencyStop
from .permissions import PermissionSet

# Kinds that physically drive the game and therefore require focus + confidence.
_GAME_AFFECTING = {ActionKind.MOVE, ActionKind.PRESS, ActionKind.RELEASE}


class SafetyGate:
    def __init__(
        self,
        config: AppConfig,
        permissions: PermissionSet,
        emergency: EmergencyStop,
    ) -> None:
        self.config = config
        self.permissions = permissions
        self.emergency = emergency

    def validate(
        self,
        action: Action,
        game_state: Optional[GameState] = None,
        *,
        focused: bool = True,
        target_present: bool = True,
    ) -> ActionDecision:
        # 1. Panic signal overrides everything.
        if self.emergency.is_set():
            return ActionDecision(False, None, "emergency_stop_active")

        # 2. STOP is always permitted (it is the safe state).
        if action.kind == ActionKind.STOP:
            return ActionDecision(True, action, "explicit_stop")

        # 3. Expired proposals are dropped.
        if action.is_expired():
            return ActionDecision(False, None, "action_expired")

        # 4. Kind must be on the allow-list.
        if not self.permissions.allows_action_kind(action.kind):
            return ActionDecision(False, None, f"action_kind_not_permitted:{action.kind.value}")

        # 5. Routes must be pre-authorised.
        route_id = action.parameters.get("route_id")
        if route_id is not None and not self.permissions.allows_route(route_id):
            return ActionDecision(False, None, f"route_not_permitted:{route_id}")

        # 6. Bounded duration.
        if action.max_duration_ms > self.config.automation.max_action_duration_ms:
            return ActionDecision(
                False, None,
                f"action_duration_exceeds_limit:{action.max_duration_ms}>{self.config.automation.max_action_duration_ms}",
            )

        # 7. Focus + target presence for game-affecting actions.
        if action.kind in _GAME_AFFECTING:
            if self.config.automation.require_target_window_focus and not focused:
                return ActionDecision(False, None, "target_window_not_focused")
            if not target_present:
                return ActionDecision(False, None, "target_window_missing")
            # 8. Confidence gate.
            if (
                game_state is not None
                and game_state.confidence < self.config.automation.min_state_confidence
            ):
                return ActionDecision(
                    False, None,
                    f"state_confidence_too_low:{game_state.confidence:.3f}",
                )

        # 9. Irreversible actions need explicit confirmation.
        if action.parameters.get("irreversible") and not action.parameters.get("confirmed"):
            if self.permissions.requires_confirmation(action.kind, irreversible=True):
                return ActionDecision(False, None, "irreversible_requires_confirmation")

        return ActionDecision(True, action, "ok")
