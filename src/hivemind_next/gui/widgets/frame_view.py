"""Live frame viewer widget."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QLabel, QSizePolicy, QVBoxLayout, QWidget


class FrameView(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.label = QLabel("No signal")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setStyleSheet("background:#0b0e13; color:#5b6675;")
        self.label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.label)

    def show_frame(self, img: np.ndarray | None) -> None:
        if img is None:
            return
        if img.ndim != 3:
            return
        h, w = img.shape[:2]
        arr = np.ascontiguousarray(img[:, :, :3])
        qimg = QImage(arr.data, w, h, w * 3, QImage.Format.Format_BGR888)
        pix = QPixmap.fromImage(qimg)
        self.label.setPixmap(
            pix.scaled(self.label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        )
