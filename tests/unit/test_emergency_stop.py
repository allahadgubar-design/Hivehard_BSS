"""Emergency stop: highest-priority, releases inputs, bounded latency."""
from __future__ import annotations

import time

from hivemind_next.safety.emergency_stop import EmergencyStop


def test_trigger_sets_flag_and_runs_callbacks_once():
    es = EmergencyStop()
    calls = []
    es.register_release_callback(lambda: calls.append(1))
    es.trigger("f12")
    es.trigger("f12")  # idempotent
    assert es.is_set()
    assert es.source == "f12"
    assert calls == [1]


def test_failing_callback_does_not_block_others():
    es = EmergencyStop()
    calls = []
    es.register_release_callback(lambda: (_ for _ in ()).throw(RuntimeError("boom")))
    es.register_release_callback(lambda: calls.append("ok"))
    es.trigger("gui")
    assert es.is_set()
    assert calls == ["ok"]


def test_clear_resets():
    es = EmergencyStop()
    es.trigger("api")
    assert es.is_set()
    es.clear()
    assert not es.is_set()
    assert es.source is None


def test_release_latency_is_under_250ms():
    es = EmergencyStop()
    released = []
    es.register_release_callback(lambda: released.append(time.perf_counter()))
    start = time.perf_counter()
    es.trigger("f12")
    elapsed = time.perf_counter() - start
    assert released, "release callback must run synchronously on trigger"
    assert elapsed <= 0.250
