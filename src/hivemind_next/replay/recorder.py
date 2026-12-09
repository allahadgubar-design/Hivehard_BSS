"""Replay recorder.

Captures a full automation run as an ordered, JSON-serialisable event log plus
optional frame images. Replaying this log must reproduce the same decisions in
deterministic mode (see :mod:`replay.simulator`), which is how we regression-test
the planner/FSM without touching Roblox.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

import cv2

from ..core.types import Action, Frame, GameState, Observation

logger = logging.getLogger("hivemind_next.replay")

_RECORD_KINDS = {"frame", "observation", "state", "plan", "decision", "event"}


class ReplayRecorder:
    def __init__(self, run_id: Optional[str] = None) -> None:
        self.run_id = run_id or str(uuid4())
        self.meta: Dict[str, Any] = {"run_id": self.run_id}
        self.records: List[Dict[str, Any]] = []
        self._frame_images: Dict[str, Frame] = {}

    def set_meta(self, **kw: Any) -> None:
        self.meta.update(kw)

    def add(self, kind: str, data: Any) -> None:
        if kind not in _RECORD_KINDS:
            raise ValueError(f"unknown record kind: {kind}")
        self.records.append({"kind": kind, "data": data})

    def add_frame(self, frame: Frame) -> None:
        self._frame_images[frame.frame_id] = frame
        self.add("frame", frame.to_dict())

    def add_observation(self, obs: Observation) -> None:
        self.add("observation", obs.to_dict())

    def add_state(self, gs: GameState) -> None:
        self.add("state", gs.to_dict())

    def add_plan(self, gs: GameState, state_name: str, action: Optional[Action], reason: str) -> None:
        self.add(
            "plan",
            {
                "gs": gs.to_dict(),
                "state": state_name,
                "action": action.to_dict() if action else None,
                "reason": reason,
            },
        )

    def add_decision(self, allowed: bool, reason: str) -> None:
        self.add("decision", {"allowed": allowed, "reason": reason})

    def add_event(self, name: str, data: Any) -> None:
        self.add("event", {"name": name, "data": data})

    def records_of(self, kind: str) -> List[Dict[str, Any]]:
        """All records of a given kind (e.g. ``"plan"``), in order."""
        return [r for r in self.records if r["kind"] == kind]

    # --- persistence ---
    def save(self, base_dir: str = "replays") -> Path:
        run_dir = Path(base_dir) / self.run_id
        (run_dir / "frames").mkdir(parents=True, exist_ok=True)
        for fid, frame in self._frame_images.items():
            if frame.image is not None:
                cv2.imwrite(str(run_dir / "frames" / f"{fid}.png"), frame.image)
        with open(run_dir / "events.jsonl", "w", encoding="utf-8") as fh:
            for rec in self.records:
                fh.write(json.dumps(rec, default=str) + "\n")
        with open(run_dir / "run.json", "w", encoding="utf-8") as fh:
            json.dump(self.meta, fh, indent=2)
        return run_dir

    @classmethod
    def load(cls, run_dir: str) -> "ReplayRecorder":
        run_dir = Path(run_dir)
        rec = cls(run_id=run_dir.name)
        meta_path = run_dir / "run.json"
        if meta_path.exists():
            rec.meta = json.loads(meta_path.read_text(encoding="utf-8"))
        with open(run_dir / "events.jsonl", "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    rec.records.append(json.loads(line))
        return rec
