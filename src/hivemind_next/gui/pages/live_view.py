"""Live View page: game frame + recognition overlay."""
from __future__ import annotations

import cv2
import numpy as np
from PySide6.QtWidgets import (
    QCheckBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from ..widgets.frame_view import FrameView
from ...app.lifecycle import Application


class LiveViewPage(QWidget):
    def __init__(self, app: Application, bridge) -> None:
        super().__init__()
        self.app = app
        self.bridge = bridge
        layout = QVBoxLayout(self)

        self.view = FrameView()
        layout.addWidget(self.view, stretch=3)

        meta = QHBoxLayout()
        self.conf_label = QLabel("Confidence: -")
        self.anchors_label = QLabel("Anchors: -")
        self.hide_private = QCheckBox("Hide private areas")
        meta.addWidget(self.conf_label)
        meta.addWidget(self.anchors_label)
        meta.addWidget(self.hide_private)
        layout.addLayout(meta)

        row = QHBoxLayout()
        self.save_btn = QPushButton("Save diagnostic frame")
        self.save_btn.clicked.connect(self._save)
        row.addWidget(self.save_btn)
        layout.addLayout(row)

        bridge.frame_ready.connect(self._on_frame)
        bridge.state_ready.connect(self._on_state)

    def _on_frame(self, img: np.ndarray | None) -> None:
        if img is None:
            return
        if self.hide_private.isChecked():
            # Mask HUD regions so private info never leaves the preview.
            img = img.copy()
            cv2.rectangle(img, (0, 0), (int(img.shape[1] * 0.20), int(img.shape[0] * 0.10)), (0, 0, 0), -1)
        self.view.show_frame(img)

    def _on_state(self, gs: dict) -> None:
        self.conf_label.setText(f"Confidence: {gs.get('confidence')}")
        dets = gs.get("raw_detections") or []
        self.anchors_label.setText(f"Anchors: {len(dets)}")

    def _save(self) -> None:
        from PySide6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(self, "Save frame", "frame.png", "PNG (*.png)")
        if path and self.app.engine.platform.capture is not None:
            # Save the most recent captured frame if available.
            last = getattr(self.app.engine, "_last_frame_image", None)
            if last is not None:
                cv2.imwrite(path, last)
