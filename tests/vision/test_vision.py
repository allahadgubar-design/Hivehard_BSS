"""Vision: anchors, OCR, state estimation and pipeline behaviour."""
from __future__ import annotations

import numpy as np
import pytest

from hivemind_next.core.config import default_config
from hivemind_next.core.types import Frame, GameState, Observation, utcnow
from hivemind_next.vision.anchors import detect_anchors, measure_backpack_fill
from hivemind_next.vision.calibration import default_profile
from hivemind_next.vision.game_state import StateEstimator
from hivemind_next.vision.ocr import TemplateDigitOcr
from hivemind_next.vision.pipeline import VisionPipeline
from hivemind_next.vision.synthetic import frame_from_image, make_frame


@pytest.fixture
def profile():
    return default_profile()


def test_backpack_fill_is_measured(profile):
    assert measure_backpack_fill(make_frame(backpack_fill=0.0), profile)[0] == pytest.approx(0.0, abs=0.02)
    assert measure_backpack_fill(make_frame(backpack_fill=0.5), profile)[0] == pytest.approx(0.5, abs=0.03)
    assert measure_backpack_fill(make_frame(backpack_fill=0.98), profile)[0] == pytest.approx(0.98, abs=0.03)


def test_anchors_are_detected(profile):
    img = make_frame(honey=1200, hive=True, field=True, warning=True, dialog=True)
    labels = {d.label: d.confidence for d in detect_anchors(img, profile)}
    assert labels["backpack_bar"] > 0.5
    assert labels["honey_panel"] > 0.5
    assert labels["hive_marker"] > 0.5
    assert labels["field_marker"] > 0.5
    assert labels["warning_banner"] > 0.5
    assert labels["dialog_box"] > 0.5


def test_absent_anchors_are_not_reported(profile):
    labels = {d.label: d.confidence for d in detect_anchors(make_frame(), profile)}
    assert labels["hive_marker"] == 0.0
    assert labels["field_marker"] == 0.0
    assert labels["warning_banner"] == 0.0


def test_template_ocr_reads_numbers(profile):
    img = make_frame(honey=1234)
    x, y, w, h = profile.absolute("honey_panel", 1920, 1080)
    roi = img[y : y + h, x : x + w]
    text = TemplateDigitOcr().read(roi)
    assert text == "1234"


class _FakeClock:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self):
        from datetime import datetime, timedelta, timezone

        return datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(milliseconds=self.t)

    def advance(self, ms: float) -> None:
        self.t += ms


def _est():
    clock = _FakeClock()
    cfg = default_config().vision
    return StateEstimator(cfg, clock, default_field="sunflower"), clock


def _obs(fill=None, hive=False, field=False, honey=""):
    detected = []
    from hivemind_next.core.types import Detection

    if fill is not None:
        detected.append(
            Detection(label="backpack_bar", bbox=(0, 0, 10, 10), confidence=0.9,
                      source="template", extra={"fill": fill})
        )
    if hive:
        detected.append(Detection("hive_marker", (0, 0, 1, 1), 1.0, "template"))
    if field:
        detected.append(Detection("field_marker", (0, 0, 1, 1), 1.0, "template"))
    return Observation(frame_id="f", detected=detected, ocr_text={"honey": honey})


def test_single_frame_is_not_confirmed():
    est, clock = _est()
    gs = est.update(_obs(fill=0.5))
    assert gs.backpack_fill is None
    assert gs.confidence < 0.5


def test_three_agreeing_frames_confirm_fill():
    est, clock = _est()
    for _ in range(3):
        gs = est.update(_obs(fill=0.4))
        clock.advance(10)
    assert gs.backpack_fill == pytest.approx(0.4, abs=0.01)
    assert gs.confidence >= 0.9


def test_conflicting_frames_stay_unknown():
    est, clock = _est()
    for fill in (0.99, 0.10, 0.99):
        gs = est.update(_obs(fill=fill))
        clock.advance(10)
    assert gs.backpack_fill is None


def test_full_threshold_requires_three_frames():
    est, clock = _est()
    gs = None
    for _ in range(3):
        gs = est.update(_obs(fill=0.98))
        clock.advance(10)
    assert gs.backpack_fill >= 0.96
    assert gs.confidence >= 0.9


def test_monotonic_ramp_is_accepted():
    est, clock = _est()
    for fill in (0.1, 0.2, 0.3):
        gs = est.update(_obs(fill=fill))
        clock.advance(10)
    assert gs.backpack_fill == pytest.approx(0.3, abs=0.01)


def test_field_marker_sets_current_field():
    est, clock = _est()
    gs = est.update(_obs(field=True))
    assert gs.current_field == "sunflower"


def test_pipeline_flags_stale_frames():
    cfg = default_config()
    cfg.vision.ocr_backend = "template"
    pipe = VisionPipeline(cfg)
    frame = frame_from_image(make_frame(backpack_fill=0.5))
    frame.stale = True
    obs, gs = pipe.analyze(frame)
    assert "stale_frame" in obs.notes
    assert gs.backpack_fill is None


def test_pipeline_without_image_is_zero_confidence():
    pipe = VisionPipeline(default_config())
    frame = Frame.new(1920, 1080, image=None)
    _obs, gs = pipe.analyze(frame)
    assert gs.confidence == 0.0
    assert gs.backpack_fill is None


def test_tokens_are_detected_and_scored():
    from hivemind_next.vision.objects import detect_tokens

    img = make_frame(tokens=[(0.4, 0.4, "pollen_token"), (0.6, 0.6, "star_token")])
    tokens = detect_tokens(img)
    classes = {t.class_name for t in tokens}
    assert {"pollen_token", "star_token"} <= classes
    for t in tokens:
        assert t.detour_time_seconds >= 0.0
        assert 0.0 <= t.pickup_probability <= 1.0
