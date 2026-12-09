"""Core automation engine.

Owns the authoritative control loop:

    capture -> vision -> planner -> safety gate -> input controller -> metrics

The AI gateway is consulted only as an advisor and never bypasses the gate. Every
iteration records into the Replay recorder so runs are reproducible. The loop is
deliberately *driven* (you call :meth:`step` or :meth:`run`); tests drive it one
frame at a time with scripted input.
"""
from __future__ import annotations

import json
import logging
import time
from typing import Any, Dict, Optional
from uuid import uuid4

from .event_bus import EventBus
from .events import (
    ActionExecuted, ActionRejected, DiagnosticsEvent, FrameCaptured, LifecycleEvent,
    ObservationProduced, PlanProduced, StateUpdated, WindowEvent,
)
from ..platform.base import PlatformBundle
from ..vision.pipeline import VisionPipeline
from ..planning.planner import Planner, PlanResult
from ..safety.gate import SafetyGate
from ..safety.emergency_stop import EmergencyStop
from ..replay.recorder import ReplayRecorder
from ..storage.database import Database

logger = logging.getLogger("hivemind_next.engine")


class AutomationEngine:
    def __init__(
        self,
        config,
        bus: EventBus,
        platform: PlatformBundle,
        vision: VisionPipeline,
        planner: Planner,
        gate: SafetyGate,
        emergency: EmergencyStop,
        db: Optional[Database] = None,
        recorder: Optional[ReplayRecorder] = None,
    ) -> None:
        self.config = config
        self.bus = bus
        self.platform = platform
        self.vision = vision
        self.planner = planner
        self.gate = gate
        self.emergency = emergency
        self.db = db
        self.recorder = recorder
        self.running = False
        self.session_id: Optional[str] = None
        self.mode = self.config.automation.mode
        self._last_frame_image = None
        # Release everything if the panic fires.
        self._rel = self.emergency.register_release_callback(self._on_panic)
        # Bind the panic key.
        self.platform.hotkeys.register(self.config.automation.stop_hotkey, lambda: self.emergency.trigger("f12"))

    # --- lifecycle ---
    def start(self, mode: Optional[str] = None) -> None:
        if mode:
            self.mode = mode
        # Prototype safety rule: input is never sent until the user has
        # explicitly enabled automation. Requesting "automate" without that
        # confirmation degrades to observe instead of silently driving the game.
        if self.mode == "automate" and not self.config.automation.enabled:
            logger.warning("automate_without_user_confirmation_forced_observe")
            self.mode = "observe"
        info = self.platform.window.get_window_info()
        focused = self.platform.window.is_focused()
        self.planner.start_session(focused=focused, calibration_ok=bool(info))
        self.session_id = str(uuid4())
        if self.db is not None:
            self.db.insert_session(self.session_id, getattr(info, "title", "") or None)
        if self.recorder is not None:
            self.recorder.set_meta(mode=self.mode, session_id=self.session_id)
        self.running = True
        self.platform.capture.start()
        self.platform.hotkeys.start()
        self.bus.emit(LifecycleEvent("started", f"mode={self.mode}"))
        logger.info("engine_started", extra={"extra_fields": {"mode": self.mode, "focused": focused}})

    def stop(self) -> None:
        self.running = False
        try:
            self.platform.input.release_all()
        except Exception:
            logger.exception("release_all_failed")
        if self.session_id and self.db is not None:
            self.db.end_session(self.session_id, "stopped")
        self.bus.emit(LifecycleEvent("stopped"))
        logger.info("engine_stopped")

    def emergency_stop(self, source: str = "api") -> None:
        self.emergency.trigger(source)

    # --- single step (testable) ---
    def step(self) -> Dict[str, Any]:
        if self.emergency.is_set():
            self.platform.input.release_all()
            self.bus.emit(LifecycleEvent("stopped", "emergency"))
            return {"running": False, "emergency": True}
        if not self.running:
            return {"running": False}

        frame = self.platform.capture.next_frame(timeout=1.0)
        if frame is None:
            return {"running": True, "frame": None}

        focused = self.platform.input.is_target_focused()
        target_present = self.platform.window.get_window_info() is not None
        if not focused:
            # Spec: immediately release input and stop driving on focus loss.
            self.platform.input.release_all()
            self.bus.emit(WindowEvent(focused=False, detail="focus_lost"))

        # Spec: a stale frame is not a safe basis for control. Release everything
        # and wait for a fresh observation instead of acting on old pixels.
        max_age = getattr(self.config.automation, "max_frame_age_ms", 2000)
        if frame.stale or frame.age_ms() > max_age:
            self.platform.input.release_all()
            self.bus.emit(WindowEvent(focused=focused, detail="stale_frame"))
            if self.recorder is not None:
                self.recorder.add_event(
                    "stale_frame",
                    {"frame_id": frame.frame_id, "age_ms": round(frame.age_ms(), 1)},
                )
            return {
                "running": True,
                "state": self.planner.state.value,
                "stale": True,
                "age_ms": round(frame.age_ms(), 1),
            }

        obs, gs = self.vision.analyze(frame)
        self._last_frame_image = frame.image
        self.bus.emit(FrameCaptured(frame))
        self.bus.emit(ObservationProduced(obs))
        self.bus.emit(StateUpdated(gs))
        if self.recorder is not None:
            self.recorder.add_frame(frame)
            self.recorder.add_observation(obs)
            self.recorder.add_state(gs)
        if self.db is not None and self.session_id:
            self.db.insert_observation(self.session_id, json.dumps(gs.to_dict()), gs.confidence)

        result: PlanResult = self.planner.plan(gs, focused=focused, emergency=self.emergency.is_set())
        if self.recorder is not None:
            self.recorder.add_plan(gs, result.state.value, result.action, result.reason)
        self.bus.emit(PlanProduced(proposed_action=result.action, state_name=result.state.value))
        self.bus.emit(DiagnosticsEvent(key="runtime_state", value={
            "engine_state": result.state.value, "running": self.running, "mode": self.mode,
            "focused": focused, "target_present": target_present,
            "backpack": gs.backpack_fill, "honey": gs.honey_estimate,
        }))

        # Any non-driving state (ambiguous, recovering, stopped) must leave the
        # keyboard and mouse free. This covers low-confidence observations too.
        if result.state.value in {"WAIT_USER", "RECOVER", "STOPPED"}:
            self.platform.input.release_all()

        if result.action is None:
            return {"running": True, "state": result.state.value, "action": None}

        decision = self.gate.validate(result.action, gs, focused=focused, target_present=target_present)
        if self.recorder is not None:
            self.recorder.add_decision(decision.allowed, decision.reason)

        if not decision.allowed:
            self.platform.input.release_all()
            self.bus.emit(ActionRejected(result.action, decision.reason))
            if self.db is not None and self.session_id:
                self.db.insert_action(self.session_id, result.action.kind.value, "rejected", decision.reason)
            return {"running": True, "state": result.state.value, "allowed": False, "reason": decision.reason}

        # Observe / assist: record but do not execute.
        if self.mode == "observe" or self.mode == "assist":
            return {"running": True, "state": result.state.value, "allowed": True, "executed": False}

        self.platform.input.send_action(decision.approved_action)
        self.bus.emit(ActionExecuted(decision.approved_action, True))
        if self.db is not None and self.session_id:
            self.db.insert_action(self.session_id, decision.approved_action.kind.value, "executed", result.reason)
        return {"running": True, "state": result.state.value, "allowed": True, "executed": True}

    def run(self, max_steps: int = 0) -> None:
        steps = 0
        interval = self.config.automation.observation_interval_ms / 1000.0
        while self.running:
            self.step()
            steps += 1
            if max_steps and steps >= max_steps:
                break
            time.sleep(interval)

    # --- internals ---
    def _on_panic(self) -> None:
        try:
            self.platform.input.release_all()
        except Exception:
            logger.exception("panic_release_failed")
        self.running = False
