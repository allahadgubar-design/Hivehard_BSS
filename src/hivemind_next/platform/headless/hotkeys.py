"""Scriptable hotkey manager for headless / test usage."""
from __future__ import annotations

from typing import Callable, Dict

from ..base import HotkeyManager


class MockHotkeyManager(HotkeyManager):
    def __init__(self) -> None:
        self._callbacks: Dict[str, Callable[[], None]] = {}
        self._running = False

    def register(self, combo: str, callback: Callable[[], None]):
        self._callbacks[combo] = callback
        return combo

    def unregister(self, token) -> None:
        self._callbacks.pop(token, None)

    def start(self) -> None:
        self._running = True

    def stop(self) -> None:
        self._running = False

    def trigger(self, combo: str) -> None:
        cb = self._callbacks.get(combo)
        if cb:
            cb()

    def simulate_f12(self) -> None:
        self.trigger("F12")
