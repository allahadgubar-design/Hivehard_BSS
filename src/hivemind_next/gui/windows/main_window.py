"""Main window: sidebar navigation + stacked pages."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QHBoxLayout, QListWidget, QMainWindow, QStackedWidget, QWidget,
)

from ...app.lifecycle import Application
from ..pages.dashboard import DashboardPage
from ..pages.diagnostics import DiagnosticsPage
from ..pages.live_view import LiveViewPage
from ..pages.logs import LogsPage
from ..pages.settings import SettingsPage


class MainWindow(QMainWindow):
    def __init__(self, app: Application, bridge) -> None:
        super().__init__()
        self.setWindowTitle("Hivemind Next")
        self.resize(1180, 760)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)

        self.sidebar = QListWidget()
        for name in ("Dashboard", "Live View", "Settings", "Logs", "Diagnostics"):
            self.sidebar.addItem(name)
        self.sidebar.setCurrentRow(0)
        self.sidebar.setFixedWidth(160)

        self.stack = QStackedWidget()
        pages = [
            DashboardPage(app, bridge),
            LiveViewPage(app, bridge),
            SettingsPage(app, bridge),
            LogsPage(app, bridge),
            DiagnosticsPage(app, bridge),
        ]
        for p in pages:
            self.stack.addWidget(p)

        self.sidebar.currentRowChanged.connect(self.stack.setCurrentIndex)

        root.addWidget(self.sidebar)
        root.addWidget(self.stack, stretch=1)
