"""Intelligent Automatic Cleaner configuration and approved-applications management."""
from typing import Any, Dict, List

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from leo_cleaner.settings_manager import SettingsManager


class AutomaticCleanerPage(QWidget):
    rules_updated = Signal()
    approve_manual_path = Signal(str, str)
    revoke_path = Signal(str)

    def __init__(self, settings_manager: SettingsManager, parent=None) -> None:
        super().__init__(parent)
        self.settings = settings_manager

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        title = QLabel("Intelligent Automatic Cleaner")
        title.setObjectName("SectionTitle")
        root.addWidget(title)

        rules_card = QFrame()
        rules_card.setObjectName("Card")
        rules_layout = QVBoxLayout(rules_card)
        rules_layout.setContentsMargins(16, 14, 16, 14)
        rules_layout.setSpacing(12)

        self.enable_checkbox = QCheckBox(
            "Enable Intelligent Automatic Cleaner (OFF by default — affects ONLY approved executable paths below)"
        )
        self.enable_checkbox.setStyleSheet("font-weight: 600;")
        rules_layout.addWidget(self.enable_checkbox)

        grid = QGridLayout()
        grid.setSpacing(12)

        grid.addWidget(QLabel("CPU Usage Threshold (%):"), 0, 0)
        self.cpu_spin = QDoubleSpinBox()
        self.cpu_spin.setRange(10.0, 100.0)
        self.cpu_spin.setDecimals(1)
        grid.addWidget(self.cpu_spin, 0, 1)

        grid.addWidget(QLabel("RAM Usage Threshold (%):"), 0, 2)
        self.ram_spin = QDoubleSpinBox()
        self.ram_spin.setRange(10.0, 100.0)
        self.ram_spin.setDecimals(1)
        grid.addWidget(self.ram_spin, 0, 3)

        grid.addWidget(QLabel("Sustained Duration (seconds):"), 1, 0)
        self.duration_spin = QSpinBox()
        self.duration_spin.setRange(5, 3600)
        grid.addWidget(self.duration_spin, 1, 1)

        grid.addWidget(QLabel("Cooldown Between Actions (seconds):"), 1, 2)
        self.cooldown_spin = QSpinBox()
        self.cooldown_spin.setRange(30, 86400)
        grid.addWidget(self.cooldown_spin, 1, 3)

        rules_layout.addLayout(grid)

        save_row = QHBoxLayout()
        safety_note = QLabel(
            "Safety guarantee: LEO Windows Cleaner tasks, protected Windows processes, security tools, and unapproved apps are never touched."
        )
        safety_note.setObjectName("CardTitle")
        save_row.addWidget(safety_note)
        save_row.addStretch()

        self.save_rules_btn = QPushButton("Save Automation Rules")
        self.save_rules_btn.setObjectName("PrimaryButton")
        self.save_rules_btn.clicked.connect(self._save_rules)
        save_row.addWidget(self.save_rules_btn)
        rules_layout.addLayout(save_row)

        root.addWidget(rules_card)

        apps_card = QFrame()
        apps_card.setObjectName("Card")
        apps_layout = QVBoxLayout(apps_card)
        apps_layout.setContentsMargins(16, 14, 16, 14)
        apps_layout.setSpacing(10)

        apps_header = QHBoxLayout()
        apps_lbl = QLabel("EXPLICITLY APPROVED APPLICATIONS (MATCHED BY EXACT EXECUTABLE PATH)")
        apps_lbl.setObjectName("CardTitle")
        apps_header.addWidget(apps_lbl)
        apps_header.addStretch()

        self.browse_btn = QPushButton("Approve Executable (.exe)...")
        self.browse_btn.setObjectName("PrimaryButton")
        self.browse_btn.clicked.connect(self._browse_exe)
        apps_header.addWidget(self.browse_btn)

        self.revoke_btn = QPushButton("Revoke Selected Approval")
        self.revoke_btn.setObjectName("DangerButton")
        self.revoke_btn.clicked.connect(self._revoke_selected)
        apps_header.addWidget(self.revoke_btn)
        apps_layout.addLayout(apps_header)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([
            "Application Name",
            "Approved At (UTC)",
            "Notes",
            "Exact Executable Path",
        ])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(0, 180)
        apps_layout.addWidget(self.table)

        root.addWidget(apps_card, stretch=1)
        self.load_from_settings()

    def load_from_settings(self) -> None:
        self.enable_checkbox.setChecked(bool(self.settings.get("auto_clean_enabled", False)))
        self.cpu_spin.setValue(float(self.settings.get("cpu_threshold_percent", 85.0)))
        self.ram_spin.setValue(float(self.settings.get("ram_threshold_percent", 85.0)))
        self.duration_spin.setValue(int(self.settings.get("sustained_duration_sec", 20)))
        self.cooldown_spin.setValue(int(self.settings.get("cooldown_sec", 300)))

    def _save_rules(self) -> None:
        self.settings.update({
            "auto_clean_enabled": self.enable_checkbox.isChecked(),
            "cpu_threshold_percent": round(self.cpu_spin.value(), 1),
            "ram_threshold_percent": round(self.ram_spin.value(), 1),
            "sustained_duration_sec": int(self.duration_spin.value()),
            "cooldown_sec": int(self.cooldown_spin.value()),
        })
        self.rules_updated.emit()
        QMessageBox.information(self, "Rules Saved", "Automatic cleaner rules have been updated.")

    def update_approved_list(self, rows: List[Dict[str, Any]]) -> None:
        self.table.setRowCount(len(rows))
        for idx, item in enumerate(rows):
            self.table.setItem(idx, 0, QTableWidgetItem(str(item.get("app_name", ""))))
            ts = str(item.get("approved_at", ""))[:19].replace("T", " ")
            self.table.setItem(idx, 1, QTableWidgetItem(ts))
            self.table.setItem(idx, 2, QTableWidgetItem(str(item.get("notes", ""))))
            path_item = QTableWidgetItem(str(item.get("exe_path", "")))
            path_item.setData(Qt.ItemDataRole.UserRole, str(item.get("exe_path", "")))
            self.table.setItem(idx, 3, path_item)

    def _browse_exe(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Third-Party Application Executable to Approve",
            "",
            "Executables (*.exe)",
        )
        if not file_path:
            return
        app_name = file_path.replace("\\", "/").split("/")[-1]
        self.approve_manual_path.emit(file_path, app_name)

    def _revoke_selected(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(self, "No Selection", "Select an approved application row to revoke.")
            return
        path_item = self.table.item(row, 3)
        if not path_item:
            return
        exe_path = path_item.data(Qt.ItemDataRole.UserRole) or path_item.text()
        self.revoke_path.emit(exe_path)
