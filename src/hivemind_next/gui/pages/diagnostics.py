"""Diagnostics page: health checks + debug bundle."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QPushButton, QTextEdit, QVBoxLayout, QWidget,
)

from ...app.lifecycle import Application
from ...diagnostics.collector import collect_models, collect_system_info


class DiagnosticsPage(QWidget):
    def __init__(self, app: Application, bridge=None) -> None:
        super().__init__()
        self.app = app
        layout = QVBoxLayout(self)

        self.sys_label = QLabel("System: (click Refresh)")
        self.ai_label = QLabel("AI: (click Refresh)")
        layout.addWidget(self.sys_label)
        layout.addWidget(self.ai_label)

        self.errors = QTextEdit()
        self.errors.setReadOnly(True)
        layout.addWidget(self.errors)

        row = QHBoxLayout()
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self._refresh)
        bundle = QPushButton("Build debug bundle")
        bundle.clicked.connect(self._bundle)
        row.addWidget(refresh)
        row.addWidget(bundle)
        layout.addLayout(row)

        self._refresh()

    def _refresh(self) -> None:
        sys_info = collect_system_info()
        self.sys_label.setText(f"System: {sys_info.get('platform')} {sys_info.get('platform_version','')} | py {sys_info.get('python')}")
        ai = collect_models(self.app.ai)
        self.ai_label.setText(f"AI: {ai.get('provider')} ({ai.get('kind')}) available={ai.get('available')}")

    def _bundle(self) -> None:
        from ..dialogs.debug_bundle_dialog import DebugBundleDialog

        dlg = DebugBundleDialog(self.app, self)
        dlg.exec()
