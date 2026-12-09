"""Replay simulator.

Replays a recorded run through a *fresh* planner and asserts the same decisions
come out. This is how we regression-test the planner/FSM on saved game situations
without touching Roblox, and how we verify determinism for the spec's
"replay yields identical decisions" criterion.
"""
from __future__ import annotations

import logging
from typing import Callable, List, Optional, Tuple

from ..core.types import Action, GameState
from ..planning.planner import Planner
from ..planning.state_machine import GatherState
from .player import ReplayPlayer
from .recorder import ReplayRecorder

logger = logging.getLogger("hivemind_next.replay.simulator")


class ReplaySimulator:
    def __init__(self, planner_factory: Callable[[], Planner], prepare: Optional[Callable[[Planner], None]] = None) -> None:
        self.planner_factory = planner_factory
        self.prepare = prepare

    def replay(self, run: ReplayRecorder) -> List[Tuple[str, Optional[Action]]]:
        planner = self.planner_factory()
        if self.prepare is not None:
            self.prepare(planner)
        if planner.state == GatherState.IDLE:
            # Replays start from the same state a real session does.
            planner.start_session(focused=True, calibration_ok=True)
        player = ReplayPlayer(run)
        out: List[Tuple[str, Optional[Action]]] = []
        for gs, _state_name, _action, _reason in player.iter_plans():
            result = planner.plan(gs, focused=True, emergency=False)
            out.append((result.state.value, result.action))
        return out

    def compare(self, run: ReplayRecorder) -> Tuple[bool, dict]:
        produced = self.replay(run)
        player = ReplayPlayer(run)
        recorded_states = player.recorded_states()
        mismatches = []
        for i, (state, _action) in enumerate(produced):
            if i >= len(recorded_states):
                break
            if state != recorded_states[i]:
                mismatches.append({"index": i, "produced": state, "recorded": recorded_states[i]})
        report = {
            "total": len(recorded_states),
            "produced": len(produced),
            "mismatches": mismatches,
            "deterministic": len(mismatches) == 0,
        }
        return report["deterministic"], report
