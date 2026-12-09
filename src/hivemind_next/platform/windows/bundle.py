"""Assemble the real Windows platform bundle."""
from __future__ import annotations

from typing import Optional

from ..base import PlatformBundle
from .capture import WindowsCapture
from .hotkeys import WindowsHotkeyManager
from .input import WindowsInputController
from .window import WindowsWindowProvider


def create_windows_bundle(
    *,
    window_title: str = "Roblox",
    fps: int = 8,
    emergency_stop=None,
) -> PlatformBundle:
    window = WindowsWindowProvider()
    capture = WindowsCapture(window)
    input_ctrl = WindowsInputController(focus_provider=window.is_focused)
    hotkeys = WindowsHotkeyManager()

    # Bind the panic key to the emergency stop (higher priority than AI/planner).
    if emergency_stop is not None:
        hotkeys.register("F12", lambda: emergency_stop.trigger("f12"))

    return PlatformBundle(
        window=window, capture=capture, input=input_ctrl, hotkeys=hotkeys, backend="windows"
    )
