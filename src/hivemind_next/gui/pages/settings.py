"""Settings page: bound to the validated configuration."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QHBoxLayout, QLineEdit, QMessageBox,
    QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from ...app.lifecycle import Application
from ...core.config import save_config


class SettingsPage(QWidget):
    def __init__(self, app: Application, bridge=None) -> None:
        super().__init__()
        self.app = app
        cfg = app.config
        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.mode = QComboBox()
        self.mode.addItems(["observe", "assist", "automate"])
        self.mode.setCurrentText(cfg.automation.mode)

        self.min_conf = QSpinBox()
        self.min_conf.setRange(0, 100)
        self.min_conf.setValue(int(cfg.automation.min_state_confidence * 100))

        self.stop_key = QLineEdit(cfg.automation.stop_hotkey)
        self.fps = QSpinBox()
        self.fps.setRange(1, 120)
        self.fps.setValue(cfg.capture.fps)
        self.target = QLineEdit(cfg.capture.target_window_glob)

        self.ocr = QComboBox()
        self.ocr.addItems(["tesseract", "paddle", "dummy", "template"])
        self.ocr.setCurrentText(cfg.vision.ocr_backend)

        self.cloud = QCheckBox("Enable cloud AI")
        self.cloud.setChecked(cfg.ai.cloud_enabled)
        self.consent = QCheckBox("Allow cloud image sharing")
        self.consent.setChecked(cfg.ai.image_sharing_consent)

        form.addRow("Mode", self.mode)
        form.addRow("Min state confidence (%)", self.min_conf)
        form.addRow("Stop hotkey", self.stop_key)
        form.addRow("Capture FPS", self.fps)
        form.addRow("Target window glob", self.target)
        form.addRow("OCR backend", self.ocr)
        form.addRow(self.cloud)
        form.addRow(self.consent)
        layout.addLayout(form)

        buttons = QHBoxLayout()
        save = QPushButton("Save")
        save.clicked.connect(self._save)
        delete_history = QPushButton("Delete local history")
        delete_history.clicked.connect(self._delete_history)
        buttons.addWidget(save)
        buttons.addWidget(delete_history)
        layout.addLayout(buttons)
        layout.addStretch(1)

    def _delete_history(self) -> None:
        answer = QMessageBox.question(
            self,
            "Delete local history?",
            "This permanently deletes recorded sessions, replays and log files.\n"
            "Your settings, routes and calibration profiles are kept.\n\nContinue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        counts = self.app.delete_local_history()
        QMessageBox.information(
            self,
            "Local history deleted",
            f"Removed {counts.get('replay_runs', 0)} replay run(s) and "
            f"{counts.get('log_files', 0)} log file(s). Session history was cleared.",
        )

    def _save(self) -> None:
        cfg = self.app.config
        cfg.automation.mode = self.mode.currentText()
        cfg.automation.min_state_confidence = self.min_conf.value() / 100.0
        cfg.automation.stop_hotkey = self.stop_key.text().strip() or "F12"
        cfg.capture.fps = self.fps.value()
        cfg.capture.target_window_glob = self.target.text().strip() or "*Roblox*"
        cfg.vision.ocr_backend = self.ocr.currentText()
        cfg.ai.cloud_enabled = self.cloud.isChecked()
        cfg.ai.image_sharing_consent = self.consent.isChecked()
        save_config(cfg)
