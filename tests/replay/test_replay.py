"""Replay: recorded runs reload and reproduce identical decisions."""
from __future__ import annotations

import json

import pytest

from hivemind_next.planning.planner import Planner
from hivemind_next.replay.player import ReplayPlayer
from hivemind_next.replay.recorder import ReplayRecorder
from hivemind_next.replay.simulator import ReplaySimulator
from hivemind_next.vision.synthetic import frame_from_image, make_frame


def _run_scripted_session(app) -> None:
    frames = []
    for _ in range(3):
        frames.append(make_frame(backpack_fill=0.05, honey=1200, field=True))
    for _ in range(3):
        frames.append(make_frame(backpack_fill=0.40, honey=1800, field=True))
    for _ in range(3):
        frames.append(make_frame(backpack_fill=0.98, honey=3400, field=True))
    for _ in range(2):
        frames.append(make_frame(backpack_fill=0.98, honey=3400, hive=True))
    for _ in range(4):
        frames.append(make_frame(backpack_fill=0.02, honey=3600, hive=True))

    app.start(mode="observe")
    for img in frames:
        app.platform.capture.push_frame(frame_from_image(img))
        app.engine.step()
    app.stop()


def _planner_factory(cfg):
    def factory() -> Planner:
        planner = Planner(cfg)
        planner.start_session(focused=True, calibration_ok=True)
        return planner

    return factory


def test_recorder_rejects_unknown_kind():
    rec = ReplayRecorder()
    with pytest.raises(ValueError):
        rec.add("not_a_kind", {})


def test_recorded_run_saves_and_reloads(tmp_path):
    app = _make_app(tmp_path)
    _run_scripted_session(app)
    run_dir = app.recorder.save(str(tmp_path / "replays"))
    assert (run_dir / "events.jsonl").exists()
    assert (run_dir / "run.json").exists()

    loaded = ReplayRecorder.load(str(run_dir))
    kinds = [r["kind"] for r in loaded.records]
    assert "frame" in kinds and "observation" in kinds and "plan" in kinds
    assert len(loaded.records) == len(app.recorder.records)


def test_frames_are_saved_as_png(tmp_path):
    app = _make_app(tmp_path)
    _run_scripted_session(app)
    run_dir = app.recorder.save(str(tmp_path / "replays"))
    pngs = list((run_dir / "frames").glob("*.png"))
    assert pngs, "recorded frames should be written for replay inspection"


def test_replay_reproduces_identical_decisions(tmp_path):
    app = _make_app(tmp_path)
    _run_scripted_session(app)
    run_dir = app.recorder.save(str(tmp_path / "replays"))

    loaded = ReplayRecorder.load(str(run_dir))
    sim = ReplaySimulator(_planner_factory(app.config))
    ok, report = sim.compare(loaded)
    assert ok, f"replay diverged: {report['mismatches']}"
    assert report["total"] > 0
    assert report["produced"] == report["total"]


def test_replay_is_deterministic_across_runs(tmp_path):
    app = _make_app(tmp_path)
    _run_scripted_session(app)
    loaded = ReplayRecorder.load(str(app.recorder.save(str(tmp_path / "replays"))))

    sim = ReplaySimulator(_planner_factory(app.config))
    first = sim.replay(loaded)
    second = sim.replay(loaded)
    assert [(s, a.kind if a else None) for s, a in first] == [
        (s, a.kind if a else None) for s, a in second
    ]


def test_recorded_run_reaches_convert_and_verify(tmp_path):
    app = _make_app(tmp_path)
    _run_scripted_session(app)
    states = [p["data"]["state"] for p in app.recorder.records_of("plan")]
    assert "GATHER" in states
    assert "RETURN" in states
    assert "CONVERT" in states
    assert "VERIFY" in states


def test_player_reconstructs_typed_objects(tmp_path):
    app = _make_app(tmp_path)
    _run_scripted_session(app)
    run_dir = app.recorder.save(str(tmp_path / "replays"))
    player = ReplayPlayer.open(str(run_dir))

    states = list(player.iter_states())
    assert states and states[0].observed_at is not None
    plans = list(player.iter_plans())
    assert plans
    gs, state_name, action, reason = plans[0]
    assert isinstance(state_name, str)
    assert reason is not None


def _make_app(tmp_path):
    from hivemind_next.app.lifecycle import Application
    from hivemind_next.core.config import default_config

    cfg = default_config()
    cfg.database.path = str(tmp_path / "test.db")
    cfg.gather.default_field = "sunflower"
    cfg.vision.ocr_backend = "template"
    return Application(cfg, backend="headless", record_replay=True)
