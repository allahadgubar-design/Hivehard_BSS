"""Vision pipeline.

Runs anchors + OCR + token detection on one frame and keeps a running
:class:`StateEstimator` so callers get a temporally-consistent :class:`GameState`.
"""
from __future__ import annotations

import logging
from typing import Optional

import numpy as np

from ..core.config import AppConfig, VisionSettings
from ..core.types import Detection, Frame, GameState, Observation, utcnow
from .anchors import crop, detect_anchors
from .calibration import CalibrationProfile, default_profile
from .game_state import StateEstimator
from .ocr import DummyOcr, OcrBackend, make_ocr
from .objects import detect_tokens

logger = logging.getLogger("hivemind_next.vision.pipeline")


class VisionPipeline:
    def __init__(
        self,
        config: Optional[AppConfig] = None,
        profile: Optional[CalibrationProfile] = None,
        ocr: Optional[OcrBackend] = None,
        detect_tokens_enabled: bool = True,
    ) -> None:
        cfg = config or AppConfig()
        self.config = cfg
        self.vision: VisionSettings = cfg.vision
        self.profile = profile or default_profile()
        self.ocr: OcrBackend = ocr or make_ocr(cfg.vision.ocr_backend)
        self.detect_tokens_enabled = detect_tokens_enabled
        self.estimator = StateEstimator(
            self.vision,
            default_field=cfg.gather.default_field,
            backpack_full_threshold=cfg.gather.backpack_full_threshold,
        )

    def reset(self) -> None:
        self.estimator.reset()

    def analyze(self, frame: Frame) -> tuple[Observation, GameState]:
        if frame.image is None:
            now = utcnow()
            gs = GameState(observed_at=now, confidence=0.0, warnings=[])
            return Observation(frame_id=frame.frame_id), gs

        notes: list[str] = []
        if frame.stale or frame.age_ms() > 2000:
            notes.append("stale_frame")

        detections = detect_anchors(frame.image, self.profile)

        honey_roi = crop(frame.image, self.profile.roi_of("honey_panel", frame.image))
        honey_text = self.ocr.read(honey_roi) if self.ocr.available else ""
        ocr_text = {"honey": honey_text}

        tokens = detect_tokens(frame.image, self.profile) if self.detect_tokens_enabled else []

        obs = Observation(
            frame_id=frame.frame_id,
            detected=detections,
            ocr_text=ocr_text,
            anchors={"profile": self.profile.name},
            tokens=tokens,
            notes=notes,
        )
        gs = self.estimator.update(obs)
        return obs, gs
