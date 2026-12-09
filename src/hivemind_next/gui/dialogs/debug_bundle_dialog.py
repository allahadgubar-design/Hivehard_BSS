"""Debug-bundle dialog: preview contents, then export only on confirm."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog, QFileDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton, QTextEdit, QVBoxLayout,
)

from ...app.lifecycle import Application
from ...diagnostics.debug_bundle import DebugBundle


class DebugBundleDialog(QDialog):
    def __init__(self, app: Application, parent=None) -> None:
        super().__init__(parent)
        self.app = app
        self.bundle = DebugBundle(app)
        self.setWindowTitle("Debug bundle preview")
        self.resize(520, 420)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Review the contents below. Nothing is sent or written until you confirm."))

        self.view = QTextEdit()
        self.view.setReadOnly(True)
        layout.addWidget(self.view)

        row = QHBoxLayout()
        self.export_btn = QPushButton("Export to zip...")
        self.export_btn.clicked.connect(self._export)
        cancel = QPushButton("Close")
        cancel.clicked.connect(self.reject)
        row.addWidget(self.export_btn)
        row.addWidget(cancel)
        layout.addLayout(row)

        self.plan = self.bundle.prepare()
        self._render()

    def _render(self) -> None:
        lines = []
        for e in self.plan.entries:
            lines.append(f"- {e['name']}  ({e['size_bytes']} bytes)  {e.get('note','')}")
        lines.append(f"\nTotal: {self.plan.total_bytes()} bytes")
        self.view.setPlainText("\n".join(lines))

    def _export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save debug bundle", "hivemind_next_debug.zip", "ZIP (*.zip)")
        if not path:
            return
        try:
            out = self.bundle.export(path)
        except Exception as exc:  # pragma: no cover - defensive
            QMessageBox.critical(self, "Export failed", str(exc))
            return
        finally:
            self.bundle.cleanup()
        QMessageBox.information(self, "Exported", f"Bundle written to:\n{out}")
        self.accept()

    def closeEvent(self, event) -> None:  # pragma: no cover - cleanup
        self.bundle.cleanup()
        super().closeEvent(event)
