"""Logs page: live, redacted log stream."""
from __future__ import annotations

from PySide6.QtWidgets import QPlainTextEdit, QVBoxLayout, QWidget


class LogsPage(QWidget):
    def __init__(self, app, bridge) -> None:
        super().__init__()
        self.app = app
        layout = QVBoxLayout(self)
        self.view = QPlainTextEdit()
        self.view.setReadOnly(True)
        self.view.setStyleSheet("background:#0b0e13; color:#c9d1d9; font-family:Consolas,monospace;")
        layout.addWidget(self.view)
        if bridge is not None:
            bridge.log_ready.connect(self._on_log)

    def _on_log(self, entry: dict) -> None:
        line = f"[{entry.get('level','?')}] {entry.get('message','')}"
        self.view.appendPlainText(line)
