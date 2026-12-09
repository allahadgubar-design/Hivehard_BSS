"""Integration: engine control loop honours focus, freshness, confidence, panic.

These are the acceptance tests from the specification's Prototype 0.1 /
section 17.1: focus-loss, stale-frame, low-confidence and emergency-stop.
"""
from __future__ import annotations

import time

import pytest

from hivemind_next.core.types import Frame
from hivemind_next.vision.synthetic import frame_from_image, make_frame


def _presses(app):
    return [h for h in app.platform.input.history if h[0] in ("press", "move")]


def _push(app, img, **kw):
    app.platform.capture.push_frame(frame_from_image(img, **kw))


def _prime_gather(app):
    """Push enough frames for the estimator to confirm a 40% backpack."""
    for _ in range(3):
        _push(app, make_frame(backpack_fill=0.40, honey=1800, field=True))
        app.engine.step()


def test_engine_does_not_run_before_start(app):
    assert app.engine.step() == {"running": False}


def test_focus_loss_releases_input_and_never_presses(app):
    app.config.automation.enabled = True
    app.start("automate")
    _prime_gather(app)

    app.platform.window.set_focused(False)
    _push(app, make_frame(backpack_fill=0.40, honey=1800, field=True))
    result = app.engine.step()

    assert result["allowed"] is False
    assert result["reason"] == "target_window_not_focused"
    assert _presses(app) == []
    assert ("release_all", None) in app.platform.input.history


def test_focus_loss_releases_held_keys(app):
    app.config.automation.enabled = True
    app.start("automate")
    app.platform.input.press("W")
    presses_before = _presses(app)
    app.platform.window.set_focused(False)

    _push(app, make_frame(backpack_fill=0.40, honey=1800, field=True))
    app.engine.step()

    assert ("release", "W") in app.platform.input.history
    assert _presses(app) == presses_before


def test_stale_frame_releases_input_and_does_not_plan(app):
    app.config.automation.enabled = True
    app.start("automate")
    _prime_gather(app)
    plans_before = len(app.recorder.records_of("plan"))

    stale = frame_from_image(make_frame(backpack_fill=0.40, honey=1800, field=True))
    stale.stale = True
    app.platform.capture.push_frame(stale)
    result = app.engine.step()

    assert result["stale"] is True
    assert len(app.recorder.records_of("plan")) == plans_before
    assert _presses(app) == []
    assert ("release_all", None) in app.platform.input.history


def test_persistently_low_confidence_waits_for_user_without_input(app):
    app.config.automation.enabled = True
    app.start("automate")
    for _ in range(6):
        app.platform.capture.push_frame(Frame.new(1920, 1080, image=None))
        result = app.engine.step()

    assert result["state"] == "WAIT_USER"
    assert result["action"] is None
    assert _presses(app) == []


def test_panic_stop_releases_all_and_halts_within_250ms(app):
    app.config.automation.enabled = True
    app.start("automate")
    app.platform.input.press("W")
    app.platform.input.press("D")

    start = time.perf_counter()
    app.platform.hotkeys.simulate_f12()
    elapsed = time.perf_counter() - start

    assert elapsed <= 0.250, f"panic stop took {elapsed * 1000:.1f} ms"
    assert app.emergency.is_set()
    assert app.emergency.source == "f12"
    assert app.engine.running is False
    history = app.platform.input.history
    assert ("release", "W") in history
    assert ("release", "D") in history


def test_panic_cancels_background_tasks(app):
    app.config.automation.enabled = True
    app.start("automate")
    app.task_manager.schedule("heartbeat", 0.01, lambda: None)
    assert "heartbeat" in app.task_manager.active()

    app.platform.hotkeys.simulate_f12()

    assert app.task_manager.active() == []


def test_panic_blocks_further_steps(app):
    app.config.automation.enabled = True
    app.start("automate")
    app.emergency.trigger("gui")
    _push(app, make_frame(backpack_fill=0.40, honey=1800, field=True))
    result = app.engine.step()
    assert result["emergency"] is True
    assert _presses(app) == []


def test_observe_mode_records_but_never_executes(app):
    app.config.automation.enabled = True
    app.start("observe")
    for _ in range(4):
        _push(app, make_frame(backpack_fill=0.40, honey=1800, field=True))
        result = app.engine.step()

    assert result["state"] == "MOVE_TO_FIELD"
    assert result.get("executed") is False
    assert _presses(app) == []


def test_automate_requires_explicit_user_confirmation(app):
    assert app.config.automation.enabled is False
    app.start("automate")  # must degrade to observe
    assert app.engine.mode == "observe"
    for _ in range(4):
        _push(app, make_frame(backpack_fill=0.40, honey=1800, field=True))
        result = app.engine.step()
    assert result.get("executed") is False
    assert _presses(app) == []


def test_automate_executes_only_after_confirmation(app):
    app.config.automation.enabled = True
    app.start("automate")
    assert app.engine.mode == "automate"
    for _ in range(4):
        _push(app, make_frame(backpack_fill=0.40, honey=1800, field=True))
        app.engine.step()
    assert _presses(app), "confirmed automate mode should drive the approved action"


def test_session_is_recorded_in_database(app):
    app.start("observe")
    _push(app, make_frame(backpack_fill=0.10, honey=500, field=True))
    app.engine.step()
    app.stop()
    session = app.db.get_session(app.engine.session_id)
    assert session is not None
    assert session["status"] == "stopped"
    assert len(app.db.list_observations(app.engine.session_id)) >= 1
