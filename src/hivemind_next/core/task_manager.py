"""Lightweight task manager.

Schedules periodic background callbacks (vision cadence, heartbeat, cleanup) and
tracks them so they can be cancelled cleanly. Kept deliberately simple: a thread
per recurring task with a stop event; no IPC, no network boundaries.
"""
from __future__ import annotations

import logging
import threading
import time
from typing import Callable, Dict, List

logger = logging.getLogger("hivemind_next.core.tasks")


class TaskManager:
    def __init__(self) -> None:
        self._tasks: Dict[str, threading.Thread] = {}
        self._stops: Dict[str, threading.Event] = {}
        self._lock = threading.RLock()

    def schedule(self, name: str, interval_s: float, fn: Callable[[], None], *, daemon: bool = True) -> None:
        with self._lock:
            if name in self._tasks and self._tasks[name].is_alive():
                raise RuntimeError(f"task {name} already running")
            stop = threading.Event()
            self._stops[name] = stop

            def runner() -> None:
                while not stop.is_set():
                    try:
                        fn()
                    except Exception:
                        logger.exception("task_failed: %s", name)
                    stop.wait(interval_s)

            t = threading.Thread(target=runner, name=f"task:{name}", daemon=daemon)
            self._tasks[name] = t
            t.start()

    def cancel(self, name: str) -> None:
        with self._lock:
            stop = self._stops.get(name)
            if stop:
                stop.set()
            self._tasks.pop(name, None)
            self._stops.pop(name, None)

    def cancel_all(self) -> None:
        with self._lock:
            for stop in self._stops.values():
                stop.set()
            self._tasks.clear()
            self._stops.clear()

    def active(self) -> List[str]:
        return [n for n, t in self._tasks.items() if t.is_alive()]
