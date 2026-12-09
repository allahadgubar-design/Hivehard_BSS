"""Headless platform bundle factory (development / CI / tests)."""
from __future__ import annotations

from typing import Optional

from ..base import PlatformBundle
from .capture import MockFrameCapture
from .hotkeys import MockHotkeyManager
from .input import MockInputController
from .window import MockWindowProvider


def create_headless_bundle(
    title: str = "Roblox",
    width: int = 1920,
    height: int = 1080,
    fps: int = 8,
) -> PlatformBundle:
    window = MockWindowProvider(title=title, width=width, height=height)
    capture = MockFrameCapture(fps=fps)
    input_ctrl = MockInputController(focus_provider=window.is_focused)
    hotkeys = MockHotkeyManager()
    return PlatformBundle(
        window=window, capture=capture, input=input_ctrl, hotkeys=hotkeys, backend="headless"
    )
