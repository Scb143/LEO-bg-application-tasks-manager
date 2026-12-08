"""SQLite Activity History inspection page."""
from typing import Any, Dict, List

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class HistoryPage(QWidget):
    reload_requested = Signal()
    clear_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("Activity History")
        title.setObjectName("SectionTitle")
        header.addWidget(title)
        header.addStretch()

        self.reload_btn = QPushButton("Reload History")
        self.reload_btn.setObjectName("PrimaryButton")
        self.reload_btn.clicked.connect(self.reload_requested.emit)
        header.addWidget(self.reload_btn)

        self.clear_btn = QPushButton("Clear History")
        self.clear_btn.setObjectName("DangerButton")
        self.clear_btn.clicked.connect(self._confirm_clear)
        header.addWidget(self.clear_btn)
        root.addLayout(header)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([
            "Timestamp (UTC)",
            "Action Type",
            "Process Name",
            "PID",
            "Result",
            "Details",
            "Executable Path",
        ])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)

        th = self.table.horizontalHeader()
        th.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        th.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        th.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        th.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        th.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        th.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        th.setSectionResizeMode(6, QHeaderView.ResizeMode.Interactive)
        self.table.setColumnWidth(1, 150)
        self.table.setColumnWidth(2, 150)
        self.table.setColumnWidth(6, 220)
        root.addWidget(self.table, stretch=1)

    def set_records(self, records: List[Dict[str, Any]]) -> None:
        self.table.setUpdatesEnabled(False)
        self.table.setRowCount(len(records))
        for r, rec in enumerate(records):
            ts = str(rec.get("timestamp", ""))[:19].replace("T", " ")
            self.table.setItem(r, 0, QTableWidgetItem(ts))
            self.table.setItem(r, 1, QTableWidgetItem(str(rec.get("action_type", ""))))
            self.table.setItem(r, 2, QTableWidgetItem(str(rec.get("process_name", ""))))
            pid = rec.get("pid")
            self.table.setItem(r, 3, QTableWidgetItem(str(pid) if pid else "-"))
            self.table.setItem(r, 4, QTableWidgetItem(str(rec.get("result", ""))))
            details_item = QTableWidgetItem(str(rec.get("details", "")))
            details_item.setToolTip(str(rec.get("details", "")))
            self.table.setItem(r, 5, details_item)
            path_item = QTableWidgetItem(str(rec.get("exe_path", "")))
            path_item.setToolTip(str(rec.get("exe_path", "")))
            self.table.setItem(r, 6, path_item)
        self.table.setUpdatesEnabled(True)

    def _confirm_clear(self) -> None:
        reply = QMessageBox.question(
            self,
            "Clear Activity History",
            "Are you sure you want to permanently delete all recorded activity history?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.clear_requested.emit()
