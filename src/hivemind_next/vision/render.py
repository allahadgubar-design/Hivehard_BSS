"""Shared text-rendering constants.

Used both by synthetic-frame generation (tests / sample dataset) and by the
template digit OCR so the two agree on font, scale and thickness.
"""
from __future__ import annotations

import cv2

FONT = cv2.FONT_HERSHEY_SIMPLEX
FONT_SCALE = 0.7
FONT_THICKNESS = 2


def draw_text(img, text, org, color=(255, 255, 255), scale=FONT_SCALE, thickness=FONT_THICKNESS):
    cv2.putText(img, text, org, FONT, scale, color, thickness, lineType=cv2.LINE_AA)
