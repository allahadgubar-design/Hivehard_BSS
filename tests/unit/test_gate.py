"""Safety Gate: the single choke point that approves control actions."""
from __future__ import annotations

from datetime import timedelta

from hivemind_next.core.config import default_config
from hivemind_next.core.types import Action, ActionKind, GameState, utcnow
from hivemind_next.safety.emergency_stop import EmergencyStop
from hivemind_next.safety.gate import SafetyGate
from hivemind_next.safety.permissions import PermissionSet


def _gate(**cfg_over) -> SafetyGate:
    cfg = default_config()
    for k, v in cfg_over.items():
        setattr(cfg.automation, k, v)
    perms = PermissionSet.from_config(cfg.safety)
    return SafetyGate(cfg, perms, EmergencyStop())


def _gs(conf=0.95, **kw) -> GameState:
    kw.setdefault("observed_at", utcnow())
    kw.setdefault("confidence", conf)
    return GameState(**kw)


def test_stop_is_always_allowed():
    decision = _gate().validate(Action.stop(), _gs(), focused=False, target_present=False)
    assert decision.allowed


def test_emergency_blocks_everything():
    gate = _gate()
    gate.emergency.trigger("test")
    decision = gate.validate(Action.move("hive_default"), _gs())
    assert not decision.allowed
    assert decision.reason == "emergency_stop_active"


def test_expired_action_is_rejected():
    action = Action.move("hive_default")
    action.expires_at = utcnow() - timedelta(seconds=1)
    decision = _gate().validate(action, _gs())
    assert not decision.allowed
    assert decision.reason == "action_expired"


def test_unpermitted_kind_is_rejected():
    cfg = default_config()
    cfg.safety.allowed_action_kinds = ["WAIT"]
    gate = SafetyGate(cfg, PermissionSet.from_config(cfg.safety), EmergencyStop())
    decision = gate.validate(Action.move("hive_default"), _gs())
    assert not decision.allowed
    assert "action_kind_not_permitted" in decision.reason


def test_unpermitted_route_is_rejected():
    cfg = default_config()
    cfg.safety.allowed_routes = ["some_other_route"]
    gate = SafetyGate(cfg, PermissionSet.from_config(cfg.safety), EmergencyStop())
    decision = gate.validate(Action.move("hive_default"), _gs())
    assert not decision.allowed
    assert "route_not_permitted" in decision.reason


def test_duration_limit_is_enforced():
    decision = _gate(max_action_duration_ms=100).validate(
        Action.move("hive_default", max_duration_ms=700), _gs()
    )
    assert not decision.allowed
    assert "duration_exceeds_limit" in decision.reason


def test_focus_loss_blocks_game_affecting_actions():
    decision = _gate().validate(Action.move("hive_default"), _gs(), focused=False)
    assert not decision.allowed
    assert decision.reason == "target_window_not_focused"


def test_missing_target_window_blocks_game_affecting_actions():
    decision = _gate().validate(Action.move("hive_default"), _gs(), target_present=False)
    assert not decision.allowed
    assert decision.reason == "target_window_missing"


def test_low_confidence_blocks_game_affecting_actions():
    decision = _gate().validate(Action.move("hive_default"), _gs(conf=0.4))
    assert not decision.allowed
    assert "state_confidence_too_low" in decision.reason


def test_wait_is_not_game_affecting():
    decision = _gate().validate(Action.wait(100), _gs(conf=0.1), focused=False)
    assert decision.allowed


def test_irreversible_action_needs_confirmation():
    action = Action.new(
        ActionKind.PRESS,
        {"key": "E", "irreversible": True, "confirmed": False},
        "test",
        "convert",
    )
    decision = _gate().validate(action, _gs())
    assert not decision.allowed
    assert decision.reason == "irreversible_requires_confirmation"


def test_allowed_move_passes_all_checks():
    decision = _gate().validate(Action.move("hive_default"), _gs())
    assert decision.allowed
    assert decision.approved_action is not None
