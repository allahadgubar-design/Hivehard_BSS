"""Application composition root.

Wires every subsystem behind the interfaces and returns a single ``Application``
object. Keeping construction here means the GUI, the headless demo and the tests
all build the *same* object graph.
"""
from __future__ import annotations

import logging
import os
import shutil
from pathlib import Path
from typing import Dict, Optional

from ..ai.gateway import AIGateway
from ..core.engine import AutomationEngine
from ..core.event_bus import EventBus
from ..core.service_registry import ServiceRegistry
from ..core.state_manager import StateManager
from ..core.task_manager import TaskManager
from ..core.config import AppConfig
from ..diagnostics.logger import clear_ring
from ..platform.manager import get_platform
from ..planning.planner import Planner
from ..replay.recorder import ReplayRecorder
from ..safety.emergency_stop import EmergencyStop
from ..safety.gate import SafetyGate
from ..safety.permissions import PermissionSet
from ..storage.database import Database
from ..vision.pipeline import VisionPipeline

logger = logging.getLogger("hivemind_next.app")


class Application:
    def __init__(self, config: AppConfig, backend: str = "auto", *, record_replay: bool = True) -> None:
        self.config = config
        self.bus = EventBus()
        self.emergency = EmergencyStop()
        self.platform = get_platform(
            backend,
            window_title=config.capture.target_window_glob,
            fps=config.capture.fps,
            emergency_stop=self.emergency,
        )
        self.db = Database(config.database.path)
        self.vision = VisionPipeline(config)
        self.permissions = PermissionSet.from_config(config.safety)
        self.gate = SafetyGate(config, self.permissions, self.emergency)
        self.planner = Planner(config)
        self.ai = AIGateway(config.ai)
        self.recorder = ReplayRecorder() if record_replay else None
        self.engine = AutomationEngine(
            config, self.bus, self.platform, self.vision, self.planner, self.gate,
            self.emergency, self.db, self.recorder,
        )
        self.state_manager = StateManager(self.bus)
        self.task_manager = TaskManager()
        self.registry = ServiceRegistry()
        for name, svc in {
            "bus": self.bus, "platform": self.platform, "vision": self.vision,
            "planner": self.planner, "gate": self.gate, "emergency": self.emergency,
            "engine": self.engine, "ai": self.ai, "db": self.db, "state": self.state_manager,
        }.items():
            self.registry.register(name, svc)
        # F12 must also cancel every background task, not just the control loop.
        self.emergency.register_release_callback(self._on_panic)

    def _on_panic(self) -> None:
        try:
            self.task_manager.cancel_all()
            self.state_manager.update(running=False, engine_state="STOPPED")
        except Exception:
            logger.exception("panic_task_cancel_failed")

    def start(self, mode: Optional[str] = None) -> None:
        self.engine.start(mode)
        self.state_manager.update(mode=self.engine.mode, running=True)

    def stop(self) -> None:
        self.engine.stop()
        self.state_manager.update(running=False, engine_state="STOPPED")
        self.task_manager.cancel_all()

    def close(self) -> None:
        """Release background tasks and the database. Safe to call twice."""
        self.task_manager.cancel_all()
        try:
            self.db.close()
        except Exception:
            logger.exception("db_close_failed")

    def delete_local_history(self) -> Dict[str, int]:
        """Delete local session history, replays and logs (privacy control).

        Configuration, routes and settings are preserved. The app is stopped
        first so no new rows can be written into a database being cleared.
        """
        if self.engine.running:
            self.stop()
        self.task_manager.cancel_all()

        self.db.clear_history()
        counts = {"replay_runs": 0, "log_files": 0, "database_tables": 6}

        replay_dir = Path(os.environ.get("HMN_REPLAY_DIR", "replays"))
        if replay_dir.exists():
            for child in replay_dir.iterdir():
                try:
                    if child.is_dir():
                        shutil.rmtree(child, ignore_errors=True)
                    else:
                        child.unlink(missing_ok=True)
                    counts["replay_runs"] += 1
                except OSError:
                    logger.exception("replay_delete_failed", extra={"extra_fields": {"path": str(child)}})

        log_dir = Path(self.config.logging.dir)
        if log_dir.exists():
            for child in log_dir.iterdir():
                if child.is_file():
                    try:
                        child.unlink(missing_ok=True)
                        counts["log_files"] += 1
                    except OSError:
                        logger.exception("log_delete_failed", extra={"extra_fields": {"path": str(child)}})
        clear_ring()
        return counts
