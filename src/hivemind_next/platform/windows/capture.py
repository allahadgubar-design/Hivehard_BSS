"""Windows frame capture via GDI BitBlt (ctypes).

This is the working fallback. The spec names Windows.Graphics.Capture as the
production target; the capture interface is identical, so swapping the
implementation later does not touch any caller.
"""
from __future__ import annotations

import ctypes
import logging
import threading
from ctypes import wintypes
from typing import Optional

import numpy as np

from ..base import FrameCapture
from ...core.types import Frame

logger = logging.getLogger("hivemind_next.platform.windows")

USER32 = ctypes.windll.user32  # type: ignore[attr-defined]
GDI32 = ctypes.windll.gdi32  # type: ignore[attr-defined]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


class WindowsCapture(FrameCapture):
    def __init__(self, window_provider) -> None:
        self._window = window_provider
        self._running = False
        self._lock = threading.Lock()

    def start(self) -> None:
        self._running = True

    def stop(self) -> None:
        self._running = False

    def next_frame(self, timeout: float = 1.0) -> Optional[Frame]:
        info = self._window.get_window_info()
        if info is None or info.hwnd == 0:
            return None
        img = self._capture_hwnd(info.hwnd)
        if img is None:
            return None
        return Frame.new(
            width=img.shape[1],
            height=img.shape[0],
            dpi_scale=info.dpi_scale,
            source_window_id=str(info.hwnd),
            is_focused=info.is_focused,
            image=img,
        )

    def _capture_hwnd(self, hwnd: int) -> Optional[np.ndarray]:
        try:
            rect = wintypes.RECT()
            USER32.GetClientRect(hwnd, ctypes.byref(rect))  # type: ignore[attr-defined]
            width = rect.right - rect.left
            height = rect.bottom - rect.top
            if width <= 0 or height <= 0:
                return None
            hwnd_dc = USER32.GetDC(hwnd)  # type: ignore[attr-defined]
            mfc_dc = GDI32.CreateCompatibleDC(hwnd_dc)  # type: ignore[attr-defined]
            bitmap = GDI32.CreateCompatibleBitmap(hwnd_dc, width, height)  # type: ignore[attr-defined]
            GDI32.SelectObject(mfc_dc, bitmap)  # type: ignore[attr-defined]
            GDI32.BitBlt(mfc_dc, 0, 0, width, height, hwnd_dc, 0, 0, 0x00CC0020)  # type: ignore[attr-defined]

            bmi = BITMAPINFO()
            bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
            bmi.bmiHeader.biWidth = width
            bmi.bmiHeader.biHeight = -height
            bmi.bmiHeader.biPlanes = 1
            bmi.bmiHeader.biBitCount = 32
            buf = ctypes.create_string_buffer(width * height * 4)
            GDI32.GetDIBits(mfc_dc, bitmap, 0, height, buf, ctypes.byref(bmi), 0)  # type: ignore[attr-defined]

            img = np.frombuffer(buf, dtype=np.uint8).reshape(height, width, 4)
            img = np.ascontiguousarray(img[:, :, :3])  # drop alpha -> BGR

            GDI32.DeleteObject(bitmap)  # type: ignore[attr-defined]
            GDI32.DeleteDC(mfc_dc)  # type: ignore[attr-defined]
            USER32.ReleaseDC(hwnd, hwnd_dc)  # type: ignore[attr-defined]
            return img
        except Exception:
            logger.exception("windows_capture_failed")
            return None
