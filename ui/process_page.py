"""Process Manager page with incremental table updates and strict self-process exclusion."""
from typing import Dict, List, Set

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from leo_cleaner.csv_export import export_processes_to_csv
from leo_cleaner.process_monitor import ProcessInfo


class ProcessPage(QWidget):
    terminate_requested = Signal(list)
    approve_requested = Signal(list)

    COL_SELECT = 0
    COL_NAME = 1
    COL_PID = 2
    COL_CPU = 3
    COL_RAM_PCT = 4
    COL_RAM_MB = 5
    COL_USER = 6
    COL_STATUS = 7
    COL_CLASS = 8
    COL_PATH = 9

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._all_processes: List[ProcessInfo] = []
        self._proc_by_pid: Dict[int, ProcessInfo] = {}
        self._selected_pids: Set[int] = set()
        self._dirty: bool = False
        self._is_busy: bool = False

        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(120)
        self._search_timer.timeout.connect(self._render_table)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)

        header_row = QHBoxLayout()
        title = QLabel("Process Manager")
        title.setObjectName("SectionTitle")
        header_row.addWidget(title)
        header_row.addStretch()

        disclaimer = QLabel(
            "LEO Windows Cleaner tasks stay protected until you click 'Exit LEO Cleaner'."
        )
        disclaimer.setObjectName("CardTitle")
        header_row.addWidget(disclaimer)
        root.addLayout(header_row)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by process name, PID, user, or path...")
        self.search_input.textChanged.connect(self._search_timer.start)
        toolbar.addWidget(self.search_input, stretch=2)

        self.filter_combo = QComboBox()
        self.filter_combo.addItems([
            "All Processes",
            "Third-Party Only",
            "Protected System/Security/Self Only",
            "Approved for Auto-Clean",
        ])
        self.filter_combo.currentIndexChanged.connect(self._render_table)
        toolbar.addWidget(self.filter_combo)

        self.sort_combo = QComboBox()
        self.sort_combo.addItems([
            "Sort: Highest CPU",
            "Sort: Highest RAM",
            "Sort: Name (A-Z)",
        ])
        self.sort_combo.currentIndexChanged.connect(self._render_table)
        toolbar.addWidget(self.sort_combo)
        root.addLayout(toolbar)

        action_bar = QHBoxLayout()
        action_bar.setSpacing(8)

        self.select_all_btn = QPushButton("Select Eligible Third-Party")
        self.select_all_btn.clicked.connect(self._select_all_eligible)
        action_bar.addWidget(self.select_all_btn)

        self.clear_sel_btn = QPushButton("Clear Selection")
        self.clear_sel_btn.clicked.connect(self._clear_selection)
        action_bar.addWidget(self.clear_sel_btn)

        action_bar.addStretch()

        self.approve_btn = QPushButton("Approve for Auto-Clean")
        self.approve_btn.setObjectName("PrimaryButton")
        self.approve_btn.clicked.connect(self._on_approve_clicked)
        action_bar.addWidget(self.approve_btn)

        self.terminate_btn = QPushButton("Terminate Selected")
        self.terminate_btn.setObjectName("DangerButton")
        self.terminate_btn.clicked.connect(self._on_terminate_clicked)
        action_bar.addWidget(self.terminate_btn)

        self.export_btn = QPushButton("Export CSV")
        self.export_btn.clicked.connect(self._on_export_csv)
        action_bar.addWidget(self.export_btn)
        root.addLayout(action_bar)

        self.table = QTableWidget(0, 10)
        self.table.setHorizontalHeaderLabels([
            "Sel",
            "Process Name",
            "PID",
            "CPU %",
            "RAM %",
            "RAM (MB)",
            "Username",
            "Status",
            "Classification",
            "Executable Path",
        ])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(self.COL_SELECT, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(self.COL_SELECT, 42)
        header.setSectionResizeMode(self.COL_NAME, QHeaderView.ResizeMode.Interactive)
        self.table.setColumnWidth(self.COL_NAME, 185)
        header.setSectionResizeMode(self.COL_PID, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(self.COL_PID, 72)
        header.setSectionResizeMode(self.COL_CPU, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(self.COL_CPU, 72)
        header.setSectionResizeMode(self.COL_RAM_PCT, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(self.COL_RAM_PCT, 72)
        header.setSectionResizeMode(self.COL_RAM_MB, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(self.COL_RAM_MB, 88)
        header.setSectionResizeMode(self.COL_USER, QHeaderView.ResizeMode.Interactive)
        self.table.setColumnWidth(self.COL_USER, 145)
        header.setSectionResizeMode(self.COL_STATUS, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(self.COL_STATUS, 80)
        header.setSectionResizeMode(self.COL_CLASS, QHeaderView.ResizeMode.Interactive)
        self.table.setColumnWidth(self.COL_CLASS, 160)
        header.setSectionResizeMode(self.COL_PATH, QHeaderView.ResizeMode.Stretch)

        self.table.itemChanged.connect(self._on_item_changed)
        root.addWidget(self.table, stretch=1)

    def set_termination_busy(self, busy: bool) -> None:
        self._is_busy = busy
        self.terminate_btn.setEnabled(not busy)
        self.terminate_btn.setText("Terminating..." if busy else "Terminate Selected")

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self._dirty:
            self._render_table()

    def update_processes(self, processes: List[ProcessInfo]) -> None:
        self._all_processes = processes
        self._proc_by_pid = {p.pid: p for p in processes}
        self._selected_pids = {
            pid for pid in self._selected_pids
            if pid in self._proc_by_pid and not self._proc_by_pid[pid].is_protected
        }

        if not self.isVisible():
            self._dirty = True
            return
        self._render_table()

    def _filtered_and_sorted(self) -> List[ProcessInfo]:
        query = self.search_input.text().strip().lower()
        filter_idx = self.filter_combo.currentIndex()
        sort_idx = self.sort_combo.currentIndex()

        items: List[ProcessInfo] = []
        for p in self._all_processes:
            if filter_idx == 1 and p.is_protected:
                continue
            elif filter_idx == 2 and not p.is_protected:
                continue
            elif filter_idx == 3 and not p.is_approved:
                continue

            if query:
                if (
                    query not in p.name.lower()
                    and query not in str(p.pid)
                    and query not in p.username.lower()
                    and query not in p.exe_path.lower()
                    and query not in p.classification.lower()
                ):
                    continue

            items.append(p)

        if sort_idx == 0:
            items.sort(key=lambda x: (-x.cpu_percent, -x.ram_mb, x.name.lower()))
        elif sort_idx == 1:
            items.sort(key=lambda x: (-x.ram_mb, -x.cpu_percent, x.name.lower()))
        else:
            items.sort(key=lambda x: (x.name.lower(), x.pid))

        return items

    def _ensure_row_items(self, row: int) -> None:
        for col in range(10):
            if self.table.item(row, col) is None:
                self.table.setItem(row, col, QTableWidgetItem())

    def _render_table(self) -> None:
        self._dirty = False
        rows = self._filtered_and_sorted()

        self.table.setUpdatesEnabled(False)
        self.table.blockSignals(True)
        try:
            self.table.setRowCount(len(rows))
            protected_color = QColor("#F59E0B")
            self_color = QColor("#60A5FA")
            third_party_color = QColor("#34D399")

            for r, p in enumerate(rows):
                self._ensure_row_items(r)

                chk_item = self.table.item(r, self.COL_SELECT)
                chk_item.setData(Qt.ItemDataRole.UserRole, p.pid)
                if p.is_protected:
                    chk_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
                    chk_item.setData(Qt.ItemDataRole.CheckStateRole, None)
                    chk_item.setToolTip(f"Protected: {p.classification_reason}")
                else:
                    chk_item.setFlags(
                        Qt.ItemFlag.ItemIsEnabled
                        | Qt.ItemFlag.ItemIsUserCheckable
                        | Qt.ItemFlag.ItemIsSelectable
                    )
                    chk_item.setCheckState(
                        Qt.CheckState.Checked if p.pid in self._selected_pids else Qt.CheckState.Unchecked
                    )
                    chk_item.setToolTip("Select for manual termination or auto-clean approval")

                name_label = f"{p.name} [Approved]" if p.is_approved else p.name
                name_item = self.table.item(r, self.COL_NAME)
                if name_item.text() != name_label:
                    name_item.setText(name_label)
                    name_item.setToolTip(p.classification_reason)

                self.table.item(r, self.COL_PID).setText(str(p.pid))
                self.table.item(r, self.COL_CPU).setText(f"{p.cpu_percent:.1f}%")
                self.table.item(r, self.COL_RAM_PCT).setText(f"{p.ram_percent:.1f}%")
                self.table.item(r, self.COL_RAM_MB).setText(f"{p.ram_mb:.1f}")
                self.table.item(r, self.COL_USER).setText(p.username)
                self.table.item(r, self.COL_STATUS).setText(p.status)

                class_item = self.table.item(r, self.COL_CLASS)
                if class_item.text() != p.classification:
                    class_item.setText(p.classification)
                    class_item.setToolTip(p.classification_reason)
                    if p.classification == "Protected Self":
                        class_item.setForeground(self_color)
                    elif p.is_protected:
                        class_item.setForeground(protected_color)
                    else:
                        class_item.setForeground(third_party_color)

                path_label = p.exe_path or "(Inaccessible / System)"
                path_item = self.table.item(r, self.COL_PATH)
                if path_item.text() != path_label:
                    path_item.setText(path_label)
                    path_item.setToolTip(p.exe_path or p.classification_reason)
        finally:
            self.table.blockSignals(False)
            self.table.setUpdatesEnabled(True)

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        if item.column() != self.COL_SELECT:
            return
        pid = item.data(Qt.ItemDataRole.UserRole)
        if pid is None:
            return
        proc = self._proc_by_pid.get(int(pid))
        if proc and proc.is_protected:
            self._selected_pids.discard(int(pid))
            return
        if item.checkState() == Qt.CheckState.Checked:
            self._selected_pids.add(int(pid))
        else:
            self._selected_pids.discard(int(pid))

    def _select_all_eligible(self) -> None:
        for p in self._filtered_and_sorted():
            if not p.is_protected and p.exe_path:
                self._selected_pids.add(p.pid)
        self._render_table()

    def _clear_selection(self) -> None:
        self._selected_pids.clear()
        self._render_table()

    def _get_selected_eligible(self) -> List[ProcessInfo]:
        selected: List[ProcessInfo] = []
        for pid in self._selected_pids:
            proc = self._proc_by_pid.get(pid)
            if proc and not proc.is_protected and proc.exe_path:
                selected.append(proc)
        return selected

    def _on_terminate_clicked(self) -> None:
        if self._is_busy:
            return
        targets = self._get_selected_eligible()
        if not targets:
            QMessageBox.information(
                self,
                "No Eligible Processes Selected",
                "Select one or more third-party applications using the checkboxes first.\n"
                "(LEO Windows Cleaner tasks and protected Windows processes are excluded.)",
            )
            return
        self.terminate_requested.emit(targets)

    def _on_approve_clicked(self) -> None:
        targets = self._get_selected_eligible()
        if not targets:
            QMessageBox.information(
                self,
                "No Eligible Processes Selected",
                "Select one or more third-party applications to approve for the Intelligent Automatic Cleaner.",
            )
            return
        self.approve_requested.emit(targets)

    def _on_export_csv(self) -> None:
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Process Snapshot to CSV",
            "leo_processes_snapshot.csv",
            "CSV Files (*.csv)",
        )
        if not file_path:
            return
        try:
            export_processes_to_csv(file_path, self._filtered_and_sorted())
            QMessageBox.information(self, "Export Complete", f"Process list saved to:\n{file_path}")
        except Exception as exc:
            QMessageBox.critical(self, "Export Failed", f"Could not write CSV file:\n{exc}")
