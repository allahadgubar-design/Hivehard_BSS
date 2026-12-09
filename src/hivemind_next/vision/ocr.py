"""OCR back-ends.

* ``DummyOcr`` — returns nothing (default until a real backend is configured).
* ``TesseractOcr`` — production default, lazily imports ``pytesseract``.
* ``TemplateDigitOcr`` — a dependency-free digit reader used by the test-suite
  and sample dataset; it genuinely recognises numbers drawn with the shared
  render constants, proving the OCR plumbing without an external engine.
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Optional

import cv2
import numpy as np

from .render import FONT, FONT_SCALE, FONT_THICKNESS

logger = logging.getLogger("hivemind_next.vision.ocr")


class OcrBackend(ABC):
    @abstractmethod
    def read(self, roi: np.ndarray) -> str:
        ...

    @property
    def available(self) -> bool:
        return True


class DummyOcr(OcrBackend):
    def read(self, roi: np.ndarray) -> str:
        return ""

    @property
    def available(self) -> bool:
        return False


class TesseractOcr(OcrBackend):
    def __init__(self, lang: str = "eng", config: str = "--psm 7 digits") -> None:
        self.lang = lang
        self.config = config
        self._mod = None

    def _lazy(self):
        if self._mod is None:
            import pytesseract  # imported only when actually used
            self._mod = pytesseract
        return self._mod

    @property
    def available(self) -> bool:
        try:
            self._lazy()
            return True
        except Exception:
            return False

    def read(self, roi: np.ndarray) -> str:
        mod = self._lazy()
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY) if roi.ndim == 3 else roi
        return mod.image_to_string(gray, lang=self.lang, config=self.config).strip()


class TemplateDigitOcr(OcrBackend):
    """Recognises 0-9 rendered with the shared font/scale."""

    def __init__(self, height: int = 32) -> None:
        self.h = height
        self.templates = self._build_templates()

    def _render(self, ch: str) -> Optional[np.ndarray]:
        img = np.zeros((self.h + 12, self.h + 12), dtype=np.uint8)
        cv2.putText(img, ch, (4, self.h + 4), FONT, FONT_SCALE, 255, FONT_THICKNESS)
        ys, xs = np.where(img > 10)
        if len(xs) == 0:
            return None
        return img[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]

    def _build_templates(self):
        out = {}
        for d in "0123456789":
            t = self._render(d)
            if t is not None:
                out[d] = t
        return out

    def read(self, roi: np.ndarray) -> str:
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY) if roi.ndim == 3 else roi.copy()
        if gray.size == 0:
            return ""
        _, bin_img = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        if bin_img.mean() > 127:
            bin_img = cv2.bitwise_not(bin_img)
        contours, _ = cv2.findContours(bin_img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        boxes = []
        for c in contours:
            x, y, w, h = cv2.boundingRect(c)
            if w < 3 or h < 8:
                continue
            boxes.append((x, y, w, h))
        boxes.sort(key=lambda b: b[0])
        out = ""
        for (x, y, w, h) in boxes:
            digit = bin_img[y : y + h, x : x + w]
            digit = cv2.resize(digit, (self.h, self.h))
            best, best_score = "?", -1.0
            for d, tmpl in self.templates.items():
                tmpl_r = cv2.resize(tmpl, (self.h, self.h))
                score = float(cv2.matchTemplate(digit, tmpl_r, cv2.TM_CCOEFF_NORMED)[0][0])
                if score > best_score:
                    best_score, best = score, d
            if best_score > 0.4:
                out += best
        return out


def make_ocr(backend: str) -> OcrBackend:
    if backend == "tesseract":
        return TesseractOcr()
    if backend == "dummy":
        return DummyOcr()
    if backend == "template":
        return TemplateDigitOcr()
    raise ValueError(f"unknown ocr backend: {backend}")
