"""Pure gather FSM transitions."""
from __future__ import annotations

from hivemind_next.core.types import ActionKind, GameState, utcnow
from hivemind_next.planning.state_machine import GatherState, GatherStateMachine, StepContext


def _gs(conf=0.95, **kw) -> GameState:
    kw.setdefault("observed_at", utcnow())
    kw.setdefault("confidence", conf)
    return GameState(**kw)


def _ctx(**kw) -> StepContext:
    kw.setdefault("known_field", "sunflower")
    kw.setdefault("known_route", "hive_default")
    return StepContext(**kw)


def test_start_reaches_observe():
    fsm = GatherStateMachine()
    assert fsm.start(_ctx()) == GatherState.OBSERVE


def test_start_without_calibration_waits_for_user():
    fsm = GatherStateMachine()
    assert fsm.start(_ctx(calibration_ok=False)) == GatherState.WAIT_USER


def test_low_confidence_warms_up_before_waiting():
    fsm = GatherStateMachine()
    ctx = _ctx(warmup_frames=3)
    fsm.start(ctx)
    assert fsm.step(_gs(conf=0.1), ctx)[0] == GatherState.OBSERVE
    assert fsm.step(_gs(conf=0.1), ctx)[0] == GatherState.OBSERVE
    state, action = fsm.step(_gs(conf=0.1), ctx)
    assert state == GatherState.WAIT_USER
    assert action is None


def test_confident_observation_selects_field():
    fsm = GatherStateMachine()
    ctx = _ctx()
    fsm.start(ctx)
    state, action = fsm.step(_gs(conf=0.95), ctx)
    assert state == GatherState.SELECT_FIELD
    assert action is None


def test_select_field_emits_move():
    fsm = GatherStateMachine()
    ctx = _ctx()
    fsm.start(ctx)
    fsm.step(_gs(), ctx)  # OBSERVE -> SELECT_FIELD
    state, action = fsm.step(_gs(), ctx)
    assert state == GatherState.MOVE_TO_FIELD
    assert action is not None and action.kind == ActionKind.MOVE


def test_field_confirmation_enters_gather():
    fsm = GatherStateMachine()
    ctx = _ctx()
    fsm.start(ctx)
    fsm.step(_gs(), ctx)
    fsm.step(_gs(), ctx)  # SELECT_FIELD -> MOVE_TO_FIELD
    state, action = fsm.step(_gs(current_field="sunflower"), ctx)
    assert state == GatherState.GATHER
    assert action is not None and action.kind == ActionKind.RELEASE


def test_full_backpack_starts_return():
    fsm = GatherStateMachine()
    ctx = _ctx()
    fsm.start(ctx)
    fsm.step(_gs(), ctx)
    fsm.step(_gs(), ctx)
    fsm.step(_gs(current_field="sunflower"), ctx)  # -> GATHER
    state, _ = fsm.step(_gs(backpack_fill=0.99), ctx)
    assert state == GatherState.RETURN


def test_transient_unknown_backpack_is_tolerated_then_recovers():
    fsm = GatherStateMachine()
    ctx = _ctx()
    fsm.start(ctx)
    fsm.step(_gs(), ctx)
    fsm.step(_gs(), ctx)
    fsm.step(_gs(current_field="sunflower", backpack_fill=0.2), ctx)
    state, action = fsm.step(_gs(backpack_fill=None), ctx)
    assert state == GatherState.GATHER
    assert action is not None and action.kind == ActionKind.WAIT
    state, _ = fsm.step(_gs(backpack_fill=None), ctx)
    assert state == GatherState.GATHER
    state, _ = fsm.step(_gs(backpack_fill=None), ctx)
    assert state == GatherState.RECOVER


def test_at_hive_moves_to_convert_and_verify():
    fsm = GatherStateMachine()
    ctx = _ctx()
    fsm.start(ctx)
    fsm.step(_gs(), ctx)
    fsm.step(_gs(), ctx)
    fsm.step(_gs(current_field="sunflower"), ctx)
    fsm.step(_gs(backpack_fill=0.99), ctx)  # -> RETURN
    state, _ = fsm.step(_gs(at_hive=True), ctx)
    assert state == GatherState.CONVERT
    state, _ = fsm.step(_gs(backpack_fill=0.0), ctx)
    assert state == GatherState.VERIFY
    state, _ = fsm.step(_gs(backpack_fill=0.0), ctx)
    assert state == GatherState.SELECT_FIELD


def test_emergency_forces_stop():
    fsm = GatherStateMachine()
    ctx = _ctx()
    fsm.start(ctx)
    state, action = fsm.step(_gs(), _ctx(emergency=True))
    assert state == GatherState.STOPPED
    assert action is not None and action.kind == ActionKind.STOP


def test_wait_user_needs_confirmation():
    fsm = GatherStateMachine()
    ctx = _ctx(warmup_frames=1)
    fsm.start(ctx)
    fsm.step(_gs(conf=0.1), ctx)  # -> WAIT_USER
    state, _ = fsm.step(_gs(conf=0.1), ctx)
    assert state == GatherState.WAIT_USER
    state, _ = fsm.step(_gs(conf=0.1), _ctx(user_confirmed=True))
    assert state == GatherState.OBSERVE
