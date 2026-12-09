"""Shared pytest fixtures for the Hivemind Next test-suite."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Ensure the src layout is importable.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from hivemind_next.app.lifecycle import Application  # noqa: E402
from hivemind_next.core.config import default_config  # noqa: E402
from hivemind_next.vision.synthetic import frame_from_image, make_frame  # noqa: E402


@pytest.fixture
def cfg(tmp_path):
    c = default_config()
    c.database.path = str(tmp_path / "hmn.db")
    c.gather.default_field = "sunflower"
    c.gather.return_route_id = "hive_default"
    c.vision.ocr_backend = "template"  # dependency-free digit OCR for tests
    return c


@pytest.fixture
def app(cfg):
    application = Application(cfg, backend="headless", record_replay=True)
    yield application
    try:
        application.stop()
    finally:
        application.db.close()


@pytest.fixture
def make_frames():
    return make_frame


@pytest.fixture
def push_frame(app):
    def _push(img):
        app.platform.capture.push_frame(frame_from_image(img))
    return _push
