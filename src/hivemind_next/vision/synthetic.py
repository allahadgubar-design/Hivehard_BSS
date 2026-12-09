"""Synthetic frame generation.

Builds deterministic Bee-Swarm-like frames so the vision pipeline, the sample
dataset and the headless demo can run without Roblox, Windows or a GPU. Anchors
match ``CalibrationProfile`` defaults so detectors resolve them directly.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

import cv2
import numpy as np

from .calibration import default_profile
from .render import draw_text
from ..core.types import Frame

_PROFILE = default_profile()

# BGR colours tolerated by the anchor predicates.
_BACKPACK_FILL = (170, 200, 0)   # BGR: cyan/green fill accepted by the anchor predicate
_SCENE_BG = (12, 16, 20)
_WARNING_RED = (0, 0, 230)
_HIVE_PURPLE = (200, 60, 200)
_TEXT_WHITE = (235, 235, 235)


def make_frame(
    w: int = 1920,
    h: int = 1080,
    *,
    backpack_fill: float = 0.0,
    honey: int = 0,
    hive: bool = False,
    field: bool = False,
    warning: bool = False,
    dialog: bool = False,
    tokens: Optional[List[Tuple[float, float, str]]] = None,
) -> np.ndarray:
    img = np.full((h, w, 3), _SCENE_BG, dtype=np.uint8)

    # Honey panel (top-left text).
    hx, hy, hw, hh = _PROFILE.absolute("honey_panel", w, h)
    draw_text(img, f"{honey:,}", (hx + 6, hy + hh - 8), color=_TEXT_WHITE)

    # Backpack bar (bottom-left): dark base + proportional fill from the left.
    bx, by, bw, bh = _PROFILE.absolute("backpack_bar", w, h)
    cv2.rectangle(img, (bx, by), (bx + bw, by + bh), (30, 30, 30), -1)
    fill_w = int(bw * float(np.clip(backpack_fill, 0.0, 1.0)))
    if fill_w > 0:
        cv2.rectangle(img, (bx, by), (bx + fill_w, by + bh), _BACKPACK_FILL, -1)

    # Warning banner.
    if warning:
        wx, wy, ww, wh = _PROFILE.absolute("warning_banner", w, h)
        draw_text(img, "Disconnected", (wx + 6, wy + wh - 8), color=_WARNING_RED)

    # Hive marker.
    if hive:
        hvx, hvy, hvw, hvh = _PROFILE.absolute("hive_marker", w, h)
        cv2.rectangle(img, (hvx, hvy), (hvx + hvw, hvy + hvh), _HIVE_PURPLE, -1)

    # Field marker.
    if field:
        fx, fy, fw, fh = _PROFILE.absolute("field_marker", w, h)
        cv2.rectangle(img, (fx, fy), (fx + fw, fy + fh), (0, 200, 0), -1)

    # Dialog box (high-contrast border so the variance detector sees it).
    if dialog:
        dx, dy, dw, dh = _PROFILE.absolute("dialog_box", w, h)
        cv2.rectangle(img, (dx, dy), (dx + dw, dy + dh), (40, 40, 60), -1)
        cv2.rectangle(img, (dx, dy), (dx + dw, dy + dh), _TEXT_WHITE, 4)
        draw_text(img, "Convert?", (dx + 20, dy + 60), color=_TEXT_WHITE)
        draw_text(img, "Pollen 2500", (dx + 20, dy + 110), color=_TEXT_WHITE)

    # Tokens in the play area.
    for (fx, fy, cls) in (tokens or []):
        color = {
            "pollen_token": (0, 215, 255),
            "boost_token": (255, 0, 0),
            "star_token": (255, 0, 255),
            "potion_token": (0, 255, 0),
        }.get(cls, (0, 215, 255))
        cx, cy = int(fx * w), int(fy * h)
        cv2.circle(img, (cx, cy), 14, color, -1)

    return img


def frame_from_image(img: np.ndarray, *, focused: bool = True, frame_id: Optional[str] = None) -> Frame:
    fh, fw = img.shape[:2]
    f = Frame.new(width=fw, height=fh, source_window_id="synthetic", is_focused=focused, image=img)
    if frame_id:
        f.frame_id = frame_id
    return f
