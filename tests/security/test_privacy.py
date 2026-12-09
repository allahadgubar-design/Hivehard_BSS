"""Security & privacy acceptance tests.

Covers: cloud image sharing off by default, no secrets in logs/bundles, no
arbitrary AI commands reaching the input controller, TLS/URL safety helpers.
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from hivemind_next.ai.gateway import AIGateway
from hivemind_next.ai.providers.base import Provider
from hivemind_next.ai.providers.cloud import CloudProvider
from hivemind_next.core.config import default_config
from hivemind_next.diagnostics.debug_bundle import DebugBundle
from hivemind_next.core.types import GameState, Observation, utcnow


def test_cloud_defaults_to_off():
    cfg = default_config()
    assert cfg.ai.cloud_enabled is False
    assert cfg.ai.image_sharing_consent is False


def test_cloud_provider_refuses_image_analysis():
    provider = CloudProvider(endpoint="https://example.invalid/v1", enabled=True)
    with pytest.raises(PermissionError):
        provider.analyze_image("describe", object())


def test_gateway_refuses_images_without_consent():
    cfg = default_config()
    gateway = AIGateway(cfg.ai)
    with pytest.raises(PermissionError):
        gateway.analyze_frame("describe", object())


def test_gateway_proposes_only_validated_plans():
    cfg = default_config()
    cfg.ai.provider = "local"
    gateway = AIGateway(cfg.ai)
    gs = GameState(observed_at=utcnow(), confidence=0.95)
    obs = Observation(frame_id="f")
    plan = gateway.propose_plan(gs, obs)
    assert plan is None or isinstance(plan, dict)
    if plan is not None:
        assert "goal" in plan and "confidence" in plan


def test_invalid_model_plan_is_rejected():
    assert Provider.validate_plan_json("not json") is None
    assert Provider.validate_plan_json('{"goal": "x"}') is None  # missing confidence
    assert Provider.validate_plan_json('{"goal": "x", "confidence": 5}') is None
    good = Provider.validate_plan_json('{"goal": "gather", "confidence": 0.9, "actions": []}')
    assert good is not None


def test_ai_never_receives_input_controller():
    cfg = default_config()
    gateway = AIGateway(cfg.ai)
    assert not hasattr(gateway, "input")
    assert not hasattr(gateway, "controller")


def test_debug_bundle_contains_no_secrets(tmp_path, monkeypatch):
    from hivemind_next.app.lifecycle import Application

    monkeypatch.chdir(tmp_path)
    cfg = default_config()
    cfg.database.path = str(tmp_path / "test.db")
    cfg.ai.cloud_api_key = "sk-abcdefghijklmnop1234"
    app = Application(cfg, backend="headless", record_replay=False)

    bundle = DebugBundle(app)
    plan = bundle.prepare()
    assert plan.total_bytes() > 0
    dest = tmp_path / "bundle.zip"
    bundle.export(str(dest))
    bundle.cleanup()

    with zipfile.ZipFile(dest) as zf:
        names = zf.namelist()
        assert names
        for name in names:
            text = zf.read(name).decode("utf-8", errors="ignore")
            assert "sk-abcdefghijklmnop1234" not in text
    app.db.close()


def test_settings_export_is_secret_free(tmp_path):
    cfg = default_config()
    cfg.ai.cloud_api_key = "sk-abcdefghijklmnop1234"
    safe = json.dumps(cfg.to_safe_dict())
    assert "sk-abcdefghijklmnop1234" not in safe


def test_delete_local_history_removes_sessions_replays_and_logs(tmp_path, monkeypatch):
    from hivemind_next.app.lifecycle import Application
    from hivemind_next.vision.synthetic import frame_from_image, make_frame

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HMN_REPLAY_DIR", str(tmp_path / "replays"))
    cfg = default_config()
    cfg.database.path = str(tmp_path / "test.db")
    cfg.logging.dir = str(tmp_path / "logs")
    cfg.gather.default_field = "sunflower"
    cfg.vision.ocr_backend = "template"
    app = Application(cfg, backend="headless", record_replay=True)

    app.start("observe")
    app.platform.capture.push_frame(frame_from_image(make_frame(backpack_fill=0.1, field=True)))
    app.engine.step()
    app.stop()
    run_dir = app.recorder.save(str(tmp_path / "replays"))
    assert run_dir.exists()
    log_dir = tmp_path / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "hivemind_next.log").write_text("old", encoding="utf-8")

    counts = app.delete_local_history()

    assert not run_dir.exists()
    assert not (log_dir / "hivemind_next.log").exists()
    assert app.db.get_session(app.engine.session_id) is None
    assert counts["replay_runs"] >= 1
    assert counts["log_files"] >= 1
    app.close()
