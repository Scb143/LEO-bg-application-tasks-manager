"""Read-only Windows Startup Manager inspection page."""
from typing import List

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from leo_cleaner.startup_manager import StartupEntry


class StartupPage(QWidget):
    refresh_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._entries: List[StartupEntry] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("Startup Manager (Read-Only Inspection)")
        title.setObjectName("SectionTitle")
        header.addWidget(title)
        header.addStretch()

        self.refresh_btn = QPushButton("Refresh Startup Items")
        self.refresh_btn.setObjectName("PrimaryButton")
        self.refresh_btn.clicked.connect(self.refresh_requested.emit)
        header.addWidget(self.refresh_btn)
        root.addLayout(header)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Filter startup applications by name, command, or registry key...")
        self.search_input.textChanged.connect(self._render)
        root.addWidget(self.search_input)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([
            "Application Name",
            "Scope",
            "Registry Location",
            "Startup Command",
        ])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)

        th = self.table.horizontalHeader()
        th.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        th.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        th.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        th.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(0, 200)
        self.table.setColumnWidth(2, 290)
        root.addWidget(self.table, stretch=1)

    def set_entries(self, entries: List[StartupEntry]) -> None:
        self._entries = entries
        self._render()

    def _render(self) -> None:
        q = self.search_input.text().strip().lower()
        filtered = [
            e for e in self._entries
            if not q or q in f"{e.name} {e.scope} {e.registry_location} {e.command}".lower()
        ]
        self.table.setRowCount(len(filtered))
        for r, entry in enumerate(filtered):
            self.table.setItem(r, 0, QTableWidgetItem(entry.name))
            self.table.setItem(r, 1, QTableWidgetItem(entry.scope))
            self.table.setItem(r, 2, QTableWidgetItem(entry.registry_location))
            cmd_item = QTableWidgetItem(entry.command)
            cmd_item.setToolTip(entry.command)
            self.table.setItem(r, 3, cmd_item)
