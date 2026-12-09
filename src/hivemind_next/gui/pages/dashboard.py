"""Dashboard page: status + primary controls."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox, QFormLayout, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from ...app.lifecycle import Application


class DashboardPage(QWidget):
    def __init__(self, app: Application, bridge) -> None:
        super().__init__()
        self.app = app
        self.bridge = bridge
        layout = QVBoxLayout(self)

        self.status = QLabel("STOPPED")
        self.status.setStyleSheet("font-size:18px; font-weight:bold; color:#7ee787;")
        layout.addWidget(self.status)

        self.window_label = QLabel("Window: -")
        self.focus_label = QLabel("Focus: -")
        self.mode_label = QLabel("Mode: observe")
        self.state_label = QLabel("State: -")
        self.bp_label = QLabel("Backpack: -")
        self.honey_label = QLabel("Honey: -")
        self.session_label = QLabel("Session: -")
        for w in (self.window_label, self.focus_label, self.mode_label, self.state_label, self.bp_label, self.honey_label, self.session_label):
            layout.addWidget(w)

        controls = QHBoxLayout()
        self.start_btn = QPushButton("Start")
        self.stop_btn = QPushButton("Stop (F12)")
        self.pause_btn = QPushButton("Pause")
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["observe", "assist", "automate"])
        self.mode_combo.setCurrentText(self.app.config.automation.mode)
        controls.addWidget(self.start_btn)
        controls.addWidget(self.pause_btn)
        controls.addWidget(self.stop_btn)
        controls.addWidget(self.mode_combo)
        layout.addLayout(controls)

        controls_layout = QFormLayout()
        controls_layout.addRow("Mode", self.mode_combo)
        layout.addLayout(controls_layout)

        layout.addStretch(1)

        self.start_btn.clicked.connect(self._start)
        self.stop_btn.clicked.connect(self._stop)
        self.pause_btn.clicked.connect(self._pause)
        self.mode_combo.currentTextChanged.connect(self._mode_changed)

        bridge.state_ready.connect(self._on_state)
        bridge.runtime_ready.connect(self._on_runtime)

    def _start(self) -> None:
        mode = self.mode_combo.currentText()
        if mode == "automate":
            # Prototype rule: never drive the game without an explicit confirmation.
            from PySide6.QtWidgets import QMessageBox

            answer = QMessageBox.question(
                self,
                "Enable automation?",
                "Automate mode will send keyboard/mouse input to the Roblox window.\n\n"
                "Continue only if the game is focused and you accept the risk.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                self.mode_combo.setCurrentText("observe")
                return
            self.app.config.automation.enabled = True
        self.app.start(mode=mode)

    def _stop(self) -> None:
        self.app.stop()

    def _pause(self) -> None:
        # Pause = stop driving but keep observing.
        self.app.engine.running = False

    def _mode_changed(self, mode: str) -> None:
        self.app.config.automation.mode = mode
        self.mode_label.setText(f"Mode: {mode}")

    def _on_state(self, gs: dict) -> None:
        at_hive = gs.get("at_hive")
        self.state_label.setText(
            f"State: confidence={gs.get('confidence')} at_hive={at_hive}"
        )
        bp = gs.get("backpack_fill")
        self.bp_label.setText(f"Backpack: {bp if bp is None else round(bp, 2)}")
        honey = gs.get("honey_estimate")
        self.honey_label.setText(f"Honey: {honey}")

    def _on_runtime(self, rt: dict) -> None:
        self.status.setText(rt.get("engine_state", "STOPPED"))
        self.window_label.setText(f"Window: {rt.get('window_title') or '-'}")
        self.focus_label.setText(f"Focus: {rt.get('focused')}")
        self.mode_label.setText(f"Mode: {rt.get('mode')}")
        self.session_label.setText(f"Session running: {rt.get('running')}")
