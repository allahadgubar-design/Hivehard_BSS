"""Task manager: periodic tasks can be scheduled and fully cancelled."""
from __future__ import annotations

import time

from hivemind_next.core.task_manager import TaskManager


def test_schedule_and_cancel_all():
    tm = TaskManager()
    hits = []
    tm.schedule("tick", 0.01, lambda: hits.append(1))
    time.sleep(0.05)
    assert "tick" in tm.active()
    tm.cancel_all()
    time.sleep(0.03)
    assert tm.active() == []


def test_duplicate_name_rejected():
    import pytest

    tm = TaskManager()
    tm.schedule("tick", 0.01, lambda: None)
    try:
        with pytest.raises(RuntimeError):
            tm.schedule("tick", 0.01, lambda: None)
    finally:
        tm.cancel_all()


def test_cancel_single_task():
    tm = TaskManager()
    tm.schedule("a", 0.01, lambda: None)
    tm.schedule("b", 0.01, lambda: None)
    tm.cancel("a")
    time.sleep(0.03)
    assert "a" not in tm.active()
    tm.cancel_all()
