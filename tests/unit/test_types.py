"""Core data contracts: None means unknown, serialisation round-trips."""
from __future__ import annotations

from datetime import timedelta

from hivemind_next.core.types import (
    Action, ActionKind, Frame, GameState, Point2D, utcnow,
)


def _gs(**kw) -> GameState:
    kw.setdefault("observed_at", utcnow())
    kw.setdefault("confidence", 0.9)
    return GameState(**kw)


def test_unknown_values_stay_none_not_zero():
    gs = _gs(backpack_fill=None, at_hive=None, honey_estimate=None)
    d = gs.to_dict()
    assert d["backpack_fill"] is None
    restored = GameState.from_dict(d)
    assert restored.backpack_fill is None
    assert restored.at_hive is None


def test_real_zero_is_preserved():
    gs = _gs(backpack_fill=0.0, at_hive=False, honey_estimate=0)
    restored = GameState.from_dict(gs.to_dict())
    assert restored.backpack_fill == 0.0
    assert restored.at_hive is False
    assert restored.honey_estimate == 0


def test_game_state_roundtrip_with_nested_values():
    gs = _gs(player_position=Point2D(1.5, 2.5), current_field="sunflower")
    restored = GameState.from_dict(gs.to_dict())
    assert restored.player_position is not None
    assert restored.player_position.as_tuple() == (1.5, 2.5)
    assert restored.current_field == "sunflower"


def test_action_constructors_are_typed():
    stop = Action.stop(reason="panic")
    assert stop.kind == ActionKind.STOP
    move = Action.move("hive_default", ("W", "A"))
    assert move.kind == ActionKind.MOVE
    assert move.parameters["route_id"] == "hive_default"
    assert move.parameters["keys"] == ["W", "A"]


def test_expired_action_is_detected():
    action = Action.wait(10)
    action.expires_at = utcnow() - timedelta(seconds=1)
    assert action.is_expired()


def test_action_roundtrip():
    action = Action.move("field_to_hive_v1", ("S",), max_duration_ms=500)
    restored = Action.from_dict(action.to_dict())
    assert restored.kind == action.kind
    assert restored.parameters == action.parameters
    assert restored.max_duration_ms == 500


def test_frame_age_and_dict_roundtrip():
    frame = Frame.new(1920, 1080, source_window_id="roblox")
    assert frame.age_ms() >= 0
    restored = Frame.from_dict(frame.to_dict())
    assert restored.frame_id == frame.frame_id
    assert restored.width == 1920
    assert restored.image is None  # image is never serialised into replay JSON
