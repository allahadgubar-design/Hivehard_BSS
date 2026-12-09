"""Gather finite-state machine.

Implements the 11-state loop from the specification. The machine is *pure*: it
never touches input or vision; it only maps ``(current_state, GameState,
context)`` to ``(next_state, proposed_action)``. Every proposed action still has
to clear the Safety Gate before execution.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from ..core.types import Action, ActionKind, GameState


class GatherState(str, Enum):
    IDLE = "IDLE"
    OBSERVE = "OBSERVE"
    SELECT_FIELD = "SELECT_FIELD"
    MOVE_TO_FIELD = "MOVE_TO_FIELD"
    GATHER = "GATHER"
    RETURN = "RETURN"
    CONVERT = "CONVERT"
    VERIFY = "VERIFY"
    RECOVER = "RECOVER"
    WAIT_USER = "WAIT_USER"
    STOPPED = "STOPPED"


@dataclass
class StepContext:
    focused: bool = True
    emergency: bool = False
    mode: str = "observe"  # observe | assist | automate
    calibration_ok: bool = True
    known_field: Optional[str] = None
    known_route: Optional[str] = "hive_default"
    at_field: bool = False
    user_confirmed: bool = False
    min_confidence: float = 0.92
    backpack_full_threshold: float = 0.96
    empty_threshold: float = 0.05
    # Bounded tolerances so a couple of ambiguous frames do not deadlock the
    # loop, while a *persistent* ambiguity still falls back to WAIT_USER.
    warmup_frames: int = 5
    low_confidence_frames: int = 0
    unknown_grace_frames: int = 2
    unknown_backpack_frames: int = 0


class GatherStateMachine:
    def __init__(self) -> None:
        self.state = GatherState.IDLE
        self.last_reason = ""

    # --- lifecycle ---
    def start(self, ctx: StepContext) -> GatherState:
        if ctx.emergency:
            self.state = GatherState.STOPPED
            return self.state
        if not ctx.calibration_ok:
            self.last_reason = "calibration_missing"
            self.state = GatherState.WAIT_USER
            return self.state
        if not ctx.focused:
            self.last_reason = "window_not_focused"
            self.state = GatherState.WAIT_USER
            return self.state
        self.state = GatherState.OBSERVE
        return self.state

    def force_stop(self) -> GatherState:
        self.state = GatherState.STOPPED
        self.last_reason = "forced_stop"
        return self.state

    def step(self, gs: GameState, ctx: StepContext) -> tuple[GatherState, Optional[Action]]:
        if ctx.emergency:
            self.state = GatherState.STOPPED
            self.last_reason = "emergency"
            return self.state, Action.stop(reason="emergency")

        s = self.state
        # --- OBSERVE ---
        if s == GatherState.OBSERVE:
            if gs.confidence >= ctx.min_confidence:
                ctx.low_confidence_frames = 0
                self.state = GatherState.SELECT_FIELD
                return self.state, None
            # The estimator needs a few consecutive frames before it can confirm
            # anything; stay in OBSERVE (no input) during that warm-up instead of
            # demanding user confirmation on the very first frame.
            ctx.low_confidence_frames += 1
            if ctx.low_confidence_frames < ctx.warmup_frames:
                self.last_reason = "low_confidence_warmup"
                return self.state, None
            self.last_reason = "low_confidence"
            self.state = GatherState.WAIT_USER
            return self.state, None

        # --- SELECT_FIELD ---
        if s == GatherState.SELECT_FIELD:
            if ctx.known_field and ctx.known_route:
                self.state = GatherState.MOVE_TO_FIELD
                return self.state, Action.move(ctx.known_route, ("W",), reason="to_field")
            self.last_reason = "no_field_or_route"
            self.state = GatherState.WAIT_USER
            return self.state, None

        # --- MOVE_TO_FIELD ---
        if s == GatherState.MOVE_TO_FIELD:
            if ctx.at_field or (gs.current_field and gs.current_field == ctx.known_field):
                self.state = GatherState.GATHER
                return self.state, Action.release()
            return self.state, Action.move(ctx.known_route or "hive_default", ("W",), reason="to_field")

        # --- GATHER ---
        if s == GatherState.GATHER:
            if gs.backpack_fill is None:
                # A transient unknown (e.g. the fill bar changing between frames)
                # is tolerated briefly; a persistent one is a real fault.
                ctx.unknown_backpack_frames += 1
                if ctx.unknown_backpack_frames <= ctx.unknown_grace_frames:
                    self.last_reason = "backpack_unknown_grace"
                    return self.state, Action.wait(120, reason="backpack_unknown_grace")
                self.last_reason = "backpack_unknown"
                self.state = GatherState.RECOVER
                return self.state, Action.release()
            ctx.unknown_backpack_frames = 0
            if gs.backpack_fill >= ctx.backpack_full_threshold:
                self.state = GatherState.RETURN
                return self.state, Action.release()
            return self.state, Action.wait(120, reason="gather_tick")

        # --- RETURN ---
        if s == GatherState.RETURN:
            if gs.at_hive:
                self.state = GatherState.CONVERT
                return self.state, Action.release()
            return self.state, Action.move(ctx.known_route or "hive_default", ("S",), reason="to_hive")

        # --- CONVERT ---
        if s == GatherState.CONVERT:
            if gs.backpack_fill is not None and gs.backpack_fill <= ctx.empty_threshold:
                self.state = GatherState.VERIFY
                return self.state, None
            return self.state, Action.wait(200, reason="convert_tick")

        # --- VERIFY ---
        if s == GatherState.VERIFY:
            if gs.backpack_fill is not None and gs.backpack_fill <= ctx.empty_threshold:
                self.state = GatherState.SELECT_FIELD
                return self.state, None
            self.last_reason = "convert_not_confirmed"
            self.state = GatherState.RECOVER
            return self.state, Action.release()

        # --- RECOVER ---
        if s == GatherState.RECOVER:
            safe = gs.confidence >= ctx.min_confidence and (
                bool(gs.at_hive) or ctx.at_field or gs.current_field is not None
                or gs.backpack_fill is not None
            )
            if safe:
                self.state = GatherState.OBSERVE
                return self.state, Action.release()
            self.last_reason = "unsafe_after_recover"
            self.state = GatherState.WAIT_USER
            return self.state, Action.release()

        # --- WAIT_USER ---
        if s == GatherState.WAIT_USER:
            if ctx.user_confirmed:
                self.state = GatherState.OBSERVE
                return self.state, None
            return self.state, None

        # --- STOPPED ---
        self.state = GatherState.STOPPED
        return self.state, Action.stop(reason="already_stopped")
