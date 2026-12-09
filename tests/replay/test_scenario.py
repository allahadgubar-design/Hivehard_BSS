"""Committed replay scenario regression test.

Loads the synthetic scenario shipped under ``assets/replays/prototype-0.1`` and
asserts that it replays through a fresh planner with identical decisions.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from hivemind_next.core.config import default_config
from hivemind_next.planning.planner import Planner
from hivemind_next.replay.player import ReplayPlayer
from hivemind_next.replay.recorder import ReplayRecorder
from hivemind_next.replay.simulator import ReplaySimulator

ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "assets" / "replays" / "prototype-0.1"


def _planner_factory():
    def factory() -> Planner:
        cfg = default_config()
        cfg.gather.default_field = "sunflower"
        planner = Planner(cfg)
        planner.start_session(focused=True, calibration_ok=True)
        return planner

    return factory


@pytest.fixture(scope="module")
def run() -> ReplayRecorder:
    if not SCENARIO.exists():
        pytest.skip("committed replay scenario missing")
    return ReplayRecorder.load(str(SCENARIO))


def test_scenario_is_synthetic_and_complete(run):
    assert run.meta.get("synthetic") is True
    states = [r["data"]["state"] for r in run.records_of("plan")]
    for expected in ("GATHER", "RETURN", "CONVERT", "VERIFY"):
        assert expected in states
    assert any((SCENARIO / "frames").glob("*.png"))


def test_scenario_replays_identically(run):
    simulator = ReplaySimulator(_planner_factory())
    ok, report = simulator.compare(run)
    assert ok, f"replay diverged: {report['mismatches']}"
    assert report["total"] == report["produced"] > 0


def test_player_reconstructs_typed_state(run):
    player = ReplayPlayer(run)
    states = list(player.iter_states())
    assert states
    assert states[0].observed_at is not None
    plans = list(player.iter_plans())
    assert plans
    _gs, state_name, _action, reason = plans[0]
    assert isinstance(state_name, str)
    assert reason is not None
