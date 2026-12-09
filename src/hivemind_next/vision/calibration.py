"""Calibration profiles.

Roblox UI is resolution- and scale-dependent, so every detector works in
*relative* coordinates (fractions of the frame). A profile maps those relatives
to absolute pixels for the current capture size and records the UI scale. Real
profiles are produced by the in-app calibration flow; we ship a 1080p default.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Tuple

# Relative ROIs (x, y, w, h) as fractions of the frame.
DEFAULT_ANCHORS: Dict[str, Tuple[float, float, float, float]] = {
    "backpack_bar": (0.030, 0.885, 0.110, 0.055),
    "honey_panel": (0.020, 0.020, 0.170, 0.060),
    "warning_banner": (0.350, 0.045, 0.300, 0.060),
    "hive_marker": (0.455, 0.690, 0.090, 0.160),
    "field_marker": (0.700, 0.760, 0.080, 0.080),
    "dialog_box": (0.300, 0.300, 0.400, 0.400),
}


@dataclass
class CalibrationProfile:
    resolution: Tuple[int, int] = (1920, 1080)
    ui_scale: float = 1.0
    dpi_scale: float = 1.0
    anchors: Dict[str, Tuple[float, float, float, float]] = field(default_factory=lambda: dict(DEFAULT_ANCHORS))
    name: str = "default"

    def absolute(self, anchor: str, frame_w: int, frame_h: int) -> Tuple[int, int, int, int]:
        rx, ry, rw, rh = self.anchors[anchor]
        x = int(rx * frame_w)
        y = int(ry * frame_h)
        w = max(1, int(rw * frame_w))
        h = max(1, int(rh * frame_h))
        return (x, y, w, h)

    def roi_of(self, anchor: str, frame):
        fh, fw = frame.shape[:2]
        return self.absolute(anchor, fw, fh)


def default_profile(name: str = "bss_1920x1080_ui100") -> CalibrationProfile:
    return CalibrationProfile(name=name)
