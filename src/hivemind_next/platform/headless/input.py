"""Scriptable input controller for headless / test usage.

It records every call instead of touching the OS, and refuses nothing — the
Safety Gate is what decides whether input is *allowed*. Tests inspect
``history`` and ``held_keys`` to assert behaviour (e.g. release_all fired on
focus loss).
"""
from __future__ import annotations

from typing import Callable, List, Optional, Tuple

from ..base import InputController


class MockInputController(InputController):
    def __init__(self, focus_provider: Optional[Callable[[], bool]] = None) -> None:
        self._held: set[str] = set()
        self.history: List[Tuple] = []
        self._focus_provider = focus_provider or (lambda: True)

    def press(self, key: str) -> None:
        self._held.add(key)
        self.history.append(("press", key))

    def release(self, key: str) -> None:
        self._held.discard(key)
        self.history.append(("release", key))

    def release_all(self) -> None:
        for k in list(self._held):
            self.release(k)
        self.history.append(("release_all", None))

    def move_to(self, x: int, y: int, *, relative: bool = False) -> None:
        self.history.append(("move", x, y, relative))

    def is_target_focused(self) -> bool:
        return bool(self._focus_provider())

    def clear_history(self) -> None:
        self._held.clear()
        self.history.clear()
