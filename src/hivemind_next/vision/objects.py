"""Object / token detection.

A colour-blob detector that finds in-world tokens in the central play area and
produces :class:`TokenCandidate` records for the Token AI to score. Kept simple
and dependency-free (HSV segmentation + connected components); a trained ONNX
detector can replace it later behind the same function signature.
"""
from __future__ import annotations

import cv2
import numpy as np

from ..core.types import Detection, TokenCandidate

# class -> (hue_lo, hue_hi) in OpenCV HSV degrees (0..180), matching the
# synthetic palette and the in-game token colours.
TOKEN_CLASSES = {
    "pollen_token": (20, 45),    # gold
    "boost_token": (100, 130),   # blue
    "star_token": (140, 170),    # magenta/purple
    "potion_token": (50, 80),    # green
}

_PLAY_AREA = (0.12, 0.14, 0.76, 0.72)  # exclude HUD bars
_ASSUMED_SPEED_PX_S = 650.0


def _play_roi(frame: np.ndarray):
    fh, fw = frame.shape[:2]
    x = int(_PLAY_AREA[0] * fw)
    y = int(_PLAY_AREA[1] * fh)
    w = int(_PLAY_AREA[2] * fw)
    h = int(_PLAY_AREA[3] * fh)
    return frame[y : y + h, x : x + w], (x, y)


def detect_tokens(frame: np.ndarray, profile=None) -> list[TokenCandidate]:
    if frame is None or frame.size == 0:
        return []
    roi, offset = _play_roi(frame)
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    fh, fw = roi.shape[:2]
    cx, cy = fw / 2.0, fh / 2.0
    out: list[TokenCandidate] = []
    for cls, (hlo, hhi) in TOKEN_CLASSES.items():
        # Handle wrap-around hue (magenta crosses 180/360 boundary) simply:
        if hhi > 180 and hlo <= 180:
            lower = np.array([0, 120, 120])
            upper = np.array([hhi if hhi <= 180 else 180, 255, 255])
            m1 = cv2.inRange(hsv, lower, upper)
            lower2 = np.array([hlo if hlo >= 0 else 0, 120, 120])
            upper2 = np.array([180, 255, 255])
            m2 = cv2.inRange(hsv, lower2, upper2)
            mask = cv2.bitwise_or(m1, m2)
        else:
            mask = cv2.inRange(hsv, np.array([hlo, 120, 120]), np.array([hhi, 255, 255]))
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for c in contours:
            x, y, w, h = cv2.boundingRect(c)
            area = cv2.contourArea(c)
            if area < 40 or area > 9000 or w < 5 or h < 5:
                continue
            px = x + w / 2.0
            py = y + h / 2.0
            dist = float(np.hypot(px - cx, py - cy))
            detour = dist / _ASSUMED_SPEED_PX_S
            out.append(
                TokenCandidate(
                    class_name=cls,
                    confidence=0.8,
                    screen_position=(float(offset[0] + px), float(offset[1] + py)),
                    estimated_value=1.0,
                    detour_time_seconds=round(detour, 2),
                    pickup_probability=0.9,
                )
            )
    return out


def detect_objects(frame: np.ndarray, profile=None) -> list[Detection]:
    """Token detections in Observation form (for replay/visualisation)."""
    out: list[Detection] = []
    for t in detect_tokens(frame, profile):
        sx, sy = t.screen_position
        out.append(
            Detection(
                label=f"token:{t.class_name}",
                bbox=(sx - 8, sy - 8, sx + 8, sy + 8),
                confidence=t.confidence,
                source="onnx" if False else "color",
                extra={"detour_time_seconds": t.detour_time_seconds},
            )
        )
    return out
