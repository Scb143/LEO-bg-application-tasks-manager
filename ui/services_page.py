"""Read-only Windows Services Inspector page."""
from typing import List

from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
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

from leo_cleaner.services_manager import WindowsServiceInfo


class ServicesPage(QWidget):
    refresh_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._services: List[WindowsServiceInfo] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("Windows Services Inspector (Read-Only)")
        title.setObjectName("SectionTitle")
        header.addWidget(title)
        header.addStretch()

        self.refresh_btn = QPushButton("Refresh Services")
        self.refresh_btn.setObjectName("PrimaryButton")
        self.refresh_btn.clicked.connect(self.refresh_requested.emit)
        header.addWidget(self.refresh_btn)
        root.addLayout(header)

        self.status_banner = QLabel("")
        self.status_banner.setObjectName("CardTitle")
        self.status_banner.hide()
        root.addWidget(self.status_banner)

        filter_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by service name or display name...")
        self.search_input.textChanged.connect(self._render)
        filter_row.addWidget(self.search_input, stretch=2)

        self.state_combo = QComboBox()
        self.state_combo.addItems(["All States", "Running", "Stopped"])
        self.state_combo.currentIndexChanged.connect(self._render)
        filter_row.addWidget(self.state_combo)
        root.addLayout(filter_row)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([
            "Display Name",
            "Service Name",
            "Current State",
            "Startup Mode",
        ])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)

        th = self.table.horizontalHeader()
        th.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        th.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        th.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        th.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setColumnWidth(1, 220)
        root.addWidget(self.table, stretch=1)

    def set_services(self, services: List[WindowsServiceInfo], error_msg: str = "") -> None:
        self._services = services
        if error_msg:
            self.status_banner.setText(f"Notice: {error_msg}")
            self.status_banner.show()
        else:
            self.status_banner.hide()
        self._render()

    def _render(self) -> None:
        q = self.search_input.text().strip().lower()
        state_filter = self.state_combo.currentText()

        filtered: List[WindowsServiceInfo] = []
        for s in self._services:
            if state_filter != "All States" and s.state.lower() != state_filter.lower():
                continue
            if q and q not in f"{s.display_name} {s.service_name}".lower():
                continue
            filtered.append(s)

        self.table.setUpdatesEnabled(False)
        self.table.setRowCount(len(filtered))
        green = QColor("#34D399")
        for r, svc in enumerate(filtered):
            self.table.setItem(r, 0, QTableWidgetItem(svc.display_name))
            self.table.setItem(r, 1, QTableWidgetItem(svc.service_name))

            state_item = QTableWidgetItem(svc.state)
            if svc.state.lower() == "running":
                state_item.setForeground(green)
            self.table.setItem(r, 2, state_item)
            self.table.setItem(r, 3, QTableWidgetItem(svc.startup_mode))
        self.table.setUpdatesEnabled(True)
