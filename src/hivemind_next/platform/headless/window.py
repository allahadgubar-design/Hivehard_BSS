"""Scriptable window provider for headless / test usage."""
from __future__ import annotations

from dataclasses import replace
from typing import Optional

from ..base import WindowInfo, WindowProvider


class MockWindowProvider(WindowProvider):
    def __init__(self, title: str = "Roblox", width: int = 1920, height: int = 1080, dpi: float = 1.0) -> None:
        self._info = WindowInfo(
            title=title, hwnd=0x1234, width=width, height=height, dpi_scale=dpi, backend="headless"
        )
        self._focused = True
        self._present = True

    def find_window(self, title_glob: str) -> Optional[WindowInfo]:
        return self.get_window_info()

    def get_window_info(self) -> Optional[WindowInfo]:
        if not self._present:
            return None
        return replace(self._info, is_focused=self._focused)

    def is_focused(self) -> bool:
        return self._focused and self._present

    # --- test helpers ---
    def set_focused(self, value: bool) -> None:
        self._focused = value

    def set_present(self, value: bool) -> None:
        self._present = value
