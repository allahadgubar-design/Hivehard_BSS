"""GUI application entry.

Builds the Qt app, the shared ``Application`` object graph and a small bridge that
fans bus events onto Qt signals (thread-safe across the engine thread).
"""
from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication

from ..app.lifecycle import Application
from ..core.config import AppConfig
from ..core.events import DiagnosticsEvent, FrameCaptured, LogLine, StateUpdated
from .windows.main_window import MainWindow

_DARK_QSS = """
QWidget { background:#0d1117; color:#c9d1d9; font-family:Segoe UI, sans-serif; }
QPushButton { background:#21262d; border:1px solid #30363d; border-radius:6px; padding:6px 10px; }
QPushButton:hover { background:#30363d; }
QLineEdit, QComboBox, QSpinBox, QTextEdit, QPlainTextEdit { background:#010409; border:1px solid #30363d; border-radius:6px; }
QListWidget { background:#010409; border:1px solid #30363d; }
QLabel { color:#c9d1d9; }
"""


class GuiBridge(QObject):
    frame_ready = Signal(object)
    state_ready = Signal(object)
    log_ready = Signal(object)
    runtime_ready = Signal(object)


def run_gui(config: AppConfig) -> int:
    qapp = QApplication.instance() or QApplication([])
    qapp.setStyleSheet(_DARK_QSS)

    app_obj = Application(config, backend="auto")
    bridge = GuiBridge()
    bus = app_obj.bus

    bus.subscribe(
        FrameCaptured,
        lambda e: bridge.frame_ready.emit(e.frame.image if e.frame is not None else None),
    )
    bus.subscribe(StateUpdated, lambda e: bridge.state_ready.emit(e.state.to_dict()))
    bus.subscribe(
        LogLine, lambda e: bridge.log_ready.emit({"level": e.level, "message": e.message})
    )
    bus.subscribe(
        DiagnosticsEvent,
        lambda e: bridge.runtime_ready.emit(e.value) if e.key == "runtime_state" else None,
    )

    win = MainWindow(app_obj, bridge)
    win.show()
    try:
        return int(qapp.exec())
    finally:
        app_obj.close()
