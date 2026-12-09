"""Planner / decision layer.

Wraps the gather FSM and the session context (known field/route, whether we have
reached the field, etc.). It converts the current :class:`GameState` into a
planned :class:`Action`. In *observe* mode the proposed action is recorded but
never executed; the main loop decides that. The produced action still must clear
the Safety Gate.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from ..core.config import AppConfig
from ..core.types import Action, GameState
from .state_machine import GatherState, GatherStateMachine, StepContext


@dataclass
class PlanResult:
    state: GatherState
    action: Optional[Action]
    reason: str


class Planner:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.fsm = GatherStateMachine()
        self.ctx = StepContext()

    def start_session(self, *, focused: bool, calibration_ok: bool, user_confirmed: bool = False) -> GatherState:
        g = self.config.gather
        a = self.config.automation
        self.ctx = StepContext(
            focused=focused,
            calibration_ok=calibration_ok,
            mode=a.mode,
            known_field=g.default_field or None,
            known_route=g.return_route_id,
            min_confidence=a.min_state_confidence,
            backpack_full_threshold=g.backpack_full_threshold,
        )
        return self.fsm.start(self.ctx)

    def force_stop(self) -> GatherState:
        return self.fsm.force_stop()

    @property
    def state(self) -> GatherState:
        return self.fsm.state

    def plan(
        self,
        gs: GameState,
        *,
        focused: bool = True,
        emergency: bool = False,
        user_confirmed: bool = False,
    ) -> PlanResult:
        self.ctx.focused = focused
        self.ctx.emergency = emergency
        self.ctx.user_confirmed = user_confirmed
        next_state, action = self.fsm.step(gs, self.ctx)
        return PlanResult(state=next_state, action=action, reason=self.fsm.last_reason)
