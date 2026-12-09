"""UI anchor detection.

Working in relative ROIs from a :class:`CalibrationProfile`, we detect the
stable on-screen anchors (backpack bar, honey panel, warning banner, hive
marker, dialog box). The backpack bar is additionally *measured* to estimate
fill fraction, which feeds the temporal "backpack full?" agreement logic in the
state estimator.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

import cv2
import numpy as np

from ..core.types import Detection
from .calibration import CalibrationProfile

# Colour predicates (BGR) used to separate UI elements from the game scene.
BACKPACK_FILL = lambda b, g, r: (g > 140) & (b > 120) & (r < 110)
WARNING_RED = lambda r, g, b: (r > 150) & (g < 110) & (b < 110)
HIVE_PURPLE = lambda r, g, b: (r > 120) & (b > 120) & (g < 100)


def crop(frame: np.ndarray, rect: Tuple[int, int, int, int]) -> np.ndarray:
    x, y, w, h = rect
    return frame[y : y + h, x : x + w]


def measure_backpack_fill(frame: np.ndarray, profile: CalibrationProfile) -> Tuple[float, float]:
    """Return (fill_fraction 0..1, visibility_confidence 0..1)."""
    rect = profile.roi_of("backpack_bar", frame)
    if rect[2] <= 0 or rect[3] <= 0:
        return (0.0, 0.0)
    roi = crop(frame, rect)
    if roi.size == 0:
        return (0.0, 0.0)
    b, g, r = roi[:, :, 0], roi[:, :, 1], roi[:, :, 2]
    mask = BACKPACK_FILL(b, g, r)
    total = mask.size
    filled = float(mask.sum())
    fill = filled / total if total else 0.0
    # Visibility confidence: a clearly defined bar has both filled and empty pixels.
    visible = (filled > 0.005 * total) or (filled < 0.995 * total)
    vis_conf = 0.9 if visible else 0.3
    return (float(np.clip(fill, 0.0, 1.0)), vis_conf)


def detect_anchors(frame: np.ndarray, profile: CalibrationProfile) -> List[Detection]:
    out: List[Detection] = []
    fh, fw = frame.shape[:2]

    fill, vis = measure_backpack_fill(frame, profile)
    x, y, w, h = profile.absolute("backpack_bar", fw, fh)
    out.append(
        Detection(
            label="backpack_bar", bbox=(x, y, x + w, y + h),
            confidence=vis, source="template", extra={"fill": fill},
        )
    )

    # Honey panel: presence via non-uniform bright text region.
    out.append(_presence_detection(frame, profile, "honey_panel", lambda r, g, b: (r > 180) & (g > 180) & (b > 180), min_frac=0.01))

    # Warning banner: red text.
    out.append(_presence_detection(frame, profile, "warning_banner", WARNING_RED, min_frac=0.01))

    # Hive marker: purple landmark near the hive.
    out.append(_presence_detection(frame, profile, "hive_marker", HIVE_PURPLE, min_frac=0.01))

    # Field marker: green landmark at the target field.
    out.append(
        _presence_detection(
            frame, profile, "field_marker",
            lambda r, g, b: (g > 150) & (r < 120) & (b < 120),
            min_frac=0.01,
        )
    )

    # Dialog box: high local variance => content rendered.
    out.append(_dialog_detection(frame, profile))

    return out


def _presence_detection(frame, profile, anchor, pred, min_frac=0.01) -> Detection:
    fh, fw = frame.shape[:2]
    x, y, w, h = profile.absolute(anchor, fw, fh)
    roi = crop(frame, (x, y, w, h))
    conf = 0.0
    if roi.size:
        b, g, r = roi[:, :, 0], roi[:, :, 1], roi[:, :, 2]
        mask = pred(r, g, b)
        frac = mask.sum() / mask.size if mask.size else 0.0
        conf = float(np.clip(frac / min_frac, 0.0, 1.0)) if frac >= min_frac else 0.0
    return Detection(label=anchor, bbox=(x, y, x + w, y + h), confidence=conf, source="template")


def _dialog_detection(frame, profile) -> Detection:
    """Detect a modal dialog by its long, straight border lines.

    A plain variance test also fires on bright in-world tokens, so we look for
    the horizontal/vertical border segments that a dialog box actually has.
    """
    fh, fw = frame.shape[:2]
    x, y, w, h = profile.absolute("dialog_box", fw, fh)
    roi = crop(frame, (x, y, w, h))
    conf = 0.0
    if roi.size:
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        min_h = max(20, int(w * 0.40))
        min_v = max(20, int(h * 0.40))
        lines = cv2.HoughLinesP(
            edges, 1, np.pi / 180.0, threshold=60,
            minLineLength=min(min_h, min_v), maxLineGap=12,
        )
        horizontal = vertical = 0
        if lines is not None:
            for (x1, y1, x2, y2) in lines.reshape(-1, 4):
                if abs(int(y2) - int(y1)) <= 3 and abs(int(x2) - int(x1)) >= min_h:
                    horizontal += 1
                elif abs(int(x2) - int(x1)) <= 3 and abs(int(y2) - int(y1)) >= min_v:
                    vertical += 1
        conf = 1.0 if horizontal >= 2 and vertical >= 2 else 0.0
    return Detection(label="dialog_box", bbox=(x, y, x + w, y + h), confidence=conf, source="template")
