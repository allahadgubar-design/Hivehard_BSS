"""Windows window discovery via ``user32`` (ctypes, no extra dependency).

Production note: this finds the Roblox client window by title. The capture
module is the place that should eventually move to the Windows.Graphics.Capture
API (per the spec); window discovery via the Win32 API is fine as-is.
"""
from __future__ import annotations

import ctypes
import fnmatch
import logging
from ctypes import wintypes
from typing import List, Optional, Tuple

from ..base import WindowInfo, WindowProvider

logger = logging.getLogger("hivemind_next.platform.windows")

USER32 = ctypes.windll.user32  # type: ignore[attr-defined]
EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def _get_dpi(hwnd: int) -> float:
    try:
        if hasattr(USER32, "GetDpiForWindow"):
            dpi = USER32.GetDpiForWindow(hwnd)  # type: ignore[attr-defined]
            if dpi:
                return dpi / 96.0
        if hasattr(USER32, "GetDpiForSystem"):
            return USER32.GetDpiForSystem() / 96.0  # type: ignore[attr-defined]
    except Exception:
        pass
    return 1.0


class WindowsWindowProvider(WindowProvider):
    def find_window(self, title_glob: str) -> Optional[WindowInfo]:
        matches = self._enum(title_glob)
        if not matches:
            return None
        hwnd, title = matches[0]
        return self._info_for(hwnd, title)

    def get_window_info(self) -> Optional[WindowInfo]:
        if getattr(self, "_hwnd", 0):
            title = self._title or ""
            return self._info_for(self._hwnd, title)
        return None

    def is_focused(self) -> bool:
        try:
            fg = USER32.GetForegroundWindow()  # type: ignore[attr-defined]
            return fg == getattr(self, "_hwnd", 0)
        except Exception:
            return False

    # --- internals ---
    def _enum(self, title_glob: str) -> List[Tuple[int, str]]:
        found: List[Tuple[int, str]] = []

        def cb(hwnd, _lparam):
            if not USER32.IsWindowVisible(hwnd):  # type: ignore[attr-defined]
                return True
            length = USER32.GetWindowTextLengthW(hwnd)  # type: ignore[attr-defined]
            if length <= 0:
                return True
            buf = ctypes.create_unicode_buffer(length + 1)
            USER32.GetWindowTextW(hwnd, buf, length + 1)  # type: ignore[attr-defined]
            title = buf.value or ""
            if fnmatch.fnmatch(title, title_glob):
                found.append((hwnd, title))
            return True

        USER32.EnumWindows(EnumWindowsProc(cb), 0)  # type: ignore[attr-defined]
        return found

    def _info_for(self, hwnd: int, title: str) -> WindowInfo:
        rect = wintypes.RECT()
        USER32.GetWindowRect(hwnd, ctypes.byref(rect))  # type: ignore[attr-defined]
        width = max(0, rect.right - rect.left)
        height = max(0, rect.bottom - rect.top)
        self._hwnd = hwnd
        self._title = title
        return WindowInfo(
            title=title,
            hwnd=hwnd,
            x=rect.left,
            y=rect.top,
            width=width,
            height=height,
            is_focused=self.is_focused(),
            dpi_scale=_get_dpi(hwnd),
            backend="windows",
        )
