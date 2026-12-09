"""Replay player: reconstruct typed objects from a recorded run."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterator, List, Optional, Tuple

from ..core.types import Action, ActionKind, GameState, Observation
from .recorder import ReplayRecorder

logger = logging.getLogger("hivemind_next.replay")


class ReplayPlayer:
    def __init__(self, recorder: ReplayRecorder) -> None:
        self.rec = recorder

    @classmethod
    def open(cls, run_dir: str) -> "ReplayPlayer":
        return cls(ReplayRecorder.load(run_dir))

    def records_of(self, kind: str) -> List[dict]:
        return [r for r in self.rec.records if r["kind"] == kind]

    def iter_states(self) -> Iterator[GameState]:
        for r in self.records_of("state"):
            yield GameState.from_dict(r["data"])

    def iter_observations(self) -> Iterator[Observation]:
        for r in self.records_of("observation"):
            yield Observation.from_dict(r["data"])

    def iter_plans(self) -> Iterator[Tuple[GameState, str, Optional[Action], str]]:
        for r in self.records_of("plan"):
            d = r["data"]
            action = Action.from_dict(d["action"]) if d.get("action") else None
            yield GameState.from_dict(d["gs"]), d["state"], action, d["reason"]

    def recorded_states(self) -> List[str]:
        return [r["data"]["state"] for r in self.records_of("plan")]

    def recorded_actions(self) -> List[Optional[Action]]:
        out = []
        for r in self.records_of("plan"):
            d = r["data"]
            out.append(Action.from_dict(d["action"]) if d.get("action") else None)
        return out
