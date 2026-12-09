"""Platform bundle selection.

``auto`` chooses the real Windows back-end when running on ``win32`` and the
headless back-end everywhere else (so the same code runs in CI/Linux). The
Windows bundle wires the emergency stop to the F12 global hotkey.
"""
from __future__ import annotations

import logging
import sys
from typing import Optional

from .base import PlatformBundle

logger = logging.getLogger("hivemind_next.platform")


def get_platform(
    backend: str = "auto",
    *,
    window_title: str = "Roblox",
    fps: int = 8,
    emergency_stop=None,
) -> PlatformBundle:
    if backend == "auto":
        backend = "windows" if sys.platform == "win32" else "headless"

    if backend == "windows":
        if sys.platform != "win32":
            logger.warning("windows backend requested but not on win32; falling back to headless")
            backend = "headless"
        else:
            from .windows.bundle import create_windows_bundle

            return create_windows_bundle(
                window_title=window_title, fps=fps, emergency_stop=emergency_stop
            )

    if backend in ("headless", "testing"):
        from .headless import create_headless_bundle

        return create_headless_bundle(title=window_title, fps=fps)

    raise ValueError(f"unknown platform backend: {backend}")
