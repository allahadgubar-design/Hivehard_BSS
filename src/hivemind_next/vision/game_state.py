"""Game-state estimator.

Turns per-frame vision observations into a single :class:`GameState` with a
confidence score and timestamp. The key safety property: a state is only
*confirmed* when several consecutive observations agree (temporal agreement);
a single conflicting frame is treated as unknown rather than guessed.
"""
from __future__ import annotations

import logging
from collections import deque
from datetime import datetime, timedelta
from typing import Callable, List, Optional, Tuple

import numpy as np

from ..core.types import GameState, Observation, StateWarning, TokenCandidate, utcnow
from ..core.config import VisionSettings

logger = logging.getLogger("hivemind_next.vision.state")

_DISCONNECT_HINTS = ("disconnect", "reconnect", "lost connection", "connection lost")


class StateEstimator:
    def __init__(
        self,
        config: VisionSettings,
        clock: Callable[[], datetime] = utcnow,
        *,
        default_field: str = "",
        backpack_full_threshold: float = 0.96,
    ) -> None:
        self.cfg = config
        self._clock = clock
        self.default_field = default_field
        self.backpack_full_threshold = backpack_full_threshold
        self._backpack_history: deque[Tuple[datetime, float]] = deque()
        self._honey: Optional[int] = None

    # --- public ---
    def reset(self) -> None:
        self._backpack_history.clear()
        self._honey = None

    def update(self, obs: Observation) -> GameState:
        now = self._clock()
        bp = next((d for d in obs.detected if d.label == "backpack_bar"), None)
        if bp is not None and bp.confidence >= self.cfg.confidence_floor:
            self._backpack_history.append((now, float(bp.extra.get("fill", 0.0))))
            self._trim(now)

        fill_state, bp_conf = self._evaluate_backpack(now)

        honey_txt = "".join(ch for ch in obs.ocr_text.get("honey", "") if ch.isdigit())
        if honey_txt:
            try:
                self._honey = int(honey_txt)
            except ValueError:
                pass

        hive = self._max_conf(obs, "hive_marker")
        dialog = self._max_conf(obs, "dialog_box")
        warning = self._max_conf(obs, "warning_banner")
        field = self._max_conf(obs, "field_marker")

        at_hive = hive >= 0.6
        current_field = (self.default_field or "unknown") if field >= 0.6 else None
        dialog_open = dialog >= 0.5
        disconnected = warning >= 0.6 and self._looks_like_disconnect(obs)

        warnings: List[StateWarning] = []
        if bp_conf < 0.5:
            warnings.append(StateWarning("backpack_uncertain", "Backpack fill not confirmed by temporal agreement", "warning"))
        if disconnected:
            warnings.append(StateWarning("disconnected", "Possible connection loss detected", "critical"))

        conf = self._overall_conf(bp_conf, hive, dialog, warning)
        tokens: List[TokenCandidate] = list(obs.tokens)

        return GameState(
            observed_at=now,
            confidence=round(conf, 3),
            player_position=None,
            current_field=current_field,
            backpack_fill=fill_state,
            honey_estimate=self._honey,
            at_hive=at_hive,
            disconnected=disconnected,
            dialog_open=dialog_open,
            detected_tokens=tokens,
            warnings=warnings,
            raw_detections=list(obs.detected),
        )

    # --- internals ---
    def _trim(self, now: datetime) -> None:
        cutoff = now - timedelta(milliseconds=self.cfg.backpack_confirm_window_ms)
        while self._backpack_history and self._backpack_history[0][0] < cutoff:
            self._backpack_history.popleft()

    def _evaluate_backpack(self, now: datetime) -> Tuple[Optional[float], float]:
        n = self.cfg.backpack_confirm_frames
        window = timedelta(milliseconds=self.cfg.backpack_confirm_window_ms)
        recent = [
            f for (ts, f) in reversed(self._backpack_history)
            if now - ts <= window
        ][:n]
        if len(recent) < n:
            return (None, 0.4)
        # ``recent`` is ordered most-recent-first.
        fills = np.array(recent, dtype=float)
        thr = self.backpack_full_threshold
        empty = 0.05
        if bool((fills >= thr).all()):
            return (float(fills.mean()), 0.95)
        if bool((fills <= empty).all()):
            return (float(fills.mean()), 0.9)
        if float(np.std(fills)) < 0.05:
            return (float(fills.mean()), 0.7)
        # A monotonic ramp means the bar is genuinely filling or draining (which
        # is what happens while gathering/converting). Accept the newest value,
        # but never let a ramp cross the "full" or "empty" decision on fewer than
        # the required consecutive observations.
        diffs = np.diff(fills)
        monotonic = bool((diffs >= -1e-9).all() or (diffs <= 1e-9).all())
        if monotonic and float(fills.max()) < thr and float(fills.min()) > empty:
            return (float(fills[0]), 0.75)
        # Conflicting frames -> unknown, do NOT guess.
        return (None, 0.3)

    def _max_conf(self, obs: Observation, label: str) -> float:
        best = 0.0
        for d in obs.detected:
            if d.label == label:
                best = max(best, d.confidence)
        return best

    def _looks_like_disconnect(self, obs: Observation) -> bool:
        hay = " ".join(obs.notes).lower()
        hay += " " + obs.ocr_text.get("honey", "").lower()
        return any(h in hay for h in _DISCONNECT_HINTS)

    def _overall_conf(self, bp_conf: float, hive: float, dialog: float, warning: float) -> float:
        # A clearly observed frame (backpack bar confidently visible) is a high
        # confidence observation; extra anchors nudge it higher but we keep a sane
        # ceiling so the FSM can leave OBSERVE.
        conf = 0.0
        if bp_conf > 0.5:
            conf = 0.92
        conf += 0.03 if hive > 0.3 else 0.0
        conf += 0.02 if dialog > 0.3 else 0.0
        conf += 0.02 if warning > 0.3 else 0.0
        return float(np.clip(conf, 0.0, 0.99))
