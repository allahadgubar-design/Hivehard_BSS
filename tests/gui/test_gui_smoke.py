"""GUI smoke test.

Runs only where a Qt platform plugin is available (Windows desktop, or a Linux
box with libGL). On a headless CI without libGL the whole module is skipped
rather than failing.
"""
from __future__ import annotations

import os

import pytest

try:
    from PySide6.QtWidgets import QApplication
except Exception as _exc:  # libGL/plugin missing on headless CI
    pytest.skip(f"Qt runtime unavailable: {_exc}", allow_module_level=True)

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from hivemind_next.core.config import default_config  # noqa: E402
from hivemind_next.app.lifecycle import Application  # noqa: E402
from hivemind_next.gui.app import GuiBridge  # noqa: E402
from hivemind_next.gui.windows.main_window import MainWindow  # noqa: E402


def test_main_window_builds_all_pages(tmp_path):
    try:
        from PySide6.QtWidgets import QApplication
    except Exception as exc:  # pragma: no cover - depends on host graphics stack
        pytest.skip(f"Qt runtime unavailable: {exc}")

    try:
        qapp = QApplication.instance() or QApplication([])
    except Exception as exc:  # pragma: no cover - libGL missing etc.
        pytest.skip(f"QApplication unavailable: {exc}")

    cfg = default_config()
    cfg.database.path = str(tmp_path / "gui.db")
    app = Application(cfg, backend="headless", record_replay=False)
    try:
        bridge = GuiBridge()
        win = MainWindow(app, bridge)
        assert win.windowTitle() == "Hivemind Next"
        assert win.stack.count() == 5
        assert win.sidebar.count() == 5
    finally:
        app.db.close()
