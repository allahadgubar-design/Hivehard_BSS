"""Scriptable frame capture for headless / test usage.

Frames are pushed in by tests (or produced by an optional source callable). No
real screen is touched, so every vision/planning/safety path can be exercised
deterministically on any platform.
"""
from __future__ import annotations

import time
from collections import deque
from typing import Callable, Deque, Optional

from ..base import FrameCapture
from ...core.types import Frame


class MockFrameCapture(FrameCapture):
    def __init__(self, source: Optional[Callable[[], Optional[Frame]]] = None, fps: int = 8) -> None:
        self._frames: Deque[Frame] = deque()
        self._source = source
        self._running = False
        self._fps = max(fps, 1)

    def start(self) -> None:
        self._running = True

    def stop(self) -> None:
        self._running = False

    def push_frame(self, frame: Frame) -> None:
        self._frames.append(frame)

    def next_frame(self, timeout: float = 1.0) -> Optional[Frame]:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self._frames:
                return self._frames.popleft()
            if self._source:
                f = self._source()
                if f is not None:
                    return f
            if not self._running:
                return None
            time.sleep(1.0 / (self._fps * 2))
        return None
