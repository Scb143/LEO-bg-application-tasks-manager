"""Overview Dashboard showing real-time system health and recent activity."""
from collections import deque
from typing import Any, Deque, Dict, List

from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QProgressBar,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from leo_cleaner.process_monitor import SystemSnapshot


class SparklineWidget(QWidget):
    """Lightweight custom-painted trend line for CPU and RAM history."""

    def __init__(self, line_color: str = "#3B82F6", max_points: int = 40, parent=None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(54)
        self.setMaximumHeight(64)
        self._color = QColor(line_color)
        self._values: Deque[float] = deque([0.0] * max_points, maxlen=max_points)

    def push_value(self, val: float) -> None:
        self._values.append(max(0.0, min(100.0, float(val))))
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = self.width()
        h = self.height()
        if w <= 4 or h <= 4 or len(self._values) < 2:
            return

        pen = QPen(self._color)
        pen.setWidth(2)
        painter.setPen(pen)

        step_x = w / (len(self._values) - 1)
        points = []
        for idx, val in enumerate(self._values):
            x = idx * step_x
            y = h - 4 - ((val / 100.0) * (h - 8))
            points.append((x, y))

        for i in range(len(points) - 1):
            painter.drawLine(
                int(points[i][0]),
                int(points[i][1]),
                int(points[i + 1][0]),
                int(points[i + 1][1]),
            )


class MetricCard(QFrame):
    def __init__(self, title: str, accent_color: str = "#3B82F6", show_sparkline: bool = False) -> None:
        super().__init__()
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(6)

        self.title_lbl = QLabel(title)
        self.title_lbl.setObjectName("CardTitle")
        layout.addWidget(self.title_lbl)

        self.value_lbl = QLabel("--")
        self.value_lbl.setObjectName("MetricValue")
        layout.addWidget(self.value_lbl)

        self.sub_lbl = QLabel("")
        self.sub_lbl.setObjectName("MetricSub")
        layout.addWidget(self.sub_lbl)

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.bar.setTextVisible(False)
        layout.addWidget(self.bar)

        self.sparkline = SparklineWidget(line_color=accent_color) if show_sparkline else None
        if self.sparkline:
            layout.addWidget(self.sparkline)


class DashboardPage(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._last_auto_enabled = None

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        header_row = QHBoxLayout()
        title = QLabel("Overview Dashboard")
        title.setObjectName("SectionTitle")
        header_row.addWidget(title)
        header_row.addStretch()

        self.auto_badge = QLabel("Auto-Cleaner: OFF")
        self.auto_badge.setStyleSheet(
            "padding: 5px 12px; border-radius: 12px; background-color: #272D3A; font-weight: 600;"
        )
        header_row.addWidget(self.auto_badge)
        root.addLayout(header_row)

        grid = QGridLayout()
        grid.setSpacing(14)

        self.cpu_card = MetricCard("TOTAL CPU USAGE", "#3B82F6", show_sparkline=True)
        self.ram_card = MetricCard("TOTAL RAM USAGE", "#10B981", show_sparkline=True)
        self.disk_card = MetricCard("SYSTEM DRIVE USAGE", "#8B5CF6", show_sparkline=False)
        self.proc_card = MetricCard("VISIBLE PROCESSES", "#F59E0B", show_sparkline=False)

        grid.addWidget(self.cpu_card, 0, 0)
        grid.addWidget(self.ram_card, 0, 1)
        grid.addWidget(self.disk_card, 1, 0)
        grid.addWidget(self.proc_card, 1, 1)
        root.addLayout(grid)

        activity_card = QFrame()
        activity_card.setObjectName("Card")
        act_layout = QVBoxLayout(activity_card)
        act_layout.setContentsMargins(16, 14, 16, 14)

        act_title = QLabel("RECENT CLEANUP & APPROVAL ACTIVITY")
        act_title.setObjectName("CardTitle")
        act_layout.addWidget(act_title)

        self.recent_table = QTableWidget(0, 5)
        self.recent_table.setHorizontalHeaderLabels(
            ["Time (UTC)", "Action", "Process", "PID", "Result"]
        )
        self.recent_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.recent_table.verticalHeader().setVisible(False)
        self.recent_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.recent_table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.recent_table.setAlternatingRowColors(True)
        act_layout.addWidget(self.recent_table)

        root.addWidget(activity_card, stretch=1)

    def update_snapshot(
        self,
        snapshot: SystemSnapshot,
        approved_count: int,
        auto_enabled: bool,
    ) -> None:
        self.cpu_card.value_lbl.setText(f"{snapshot.cpu_percent:.1f}%")
        self.cpu_card.sub_lbl.setText("Real-time processor utilization")
        self.cpu_card.bar.setValue(int(snapshot.cpu_percent))
        if self.cpu_card.sparkline:
            self.cpu_card.sparkline.push_value(snapshot.cpu_percent)

        self.ram_card.value_lbl.setText(f"{snapshot.ram_percent:.1f}%")
        self.ram_card.sub_lbl.setText(
            f"{snapshot.ram_used_gb:.1f} GB used of {snapshot.ram_total_gb:.1f} GB"
        )
        self.ram_card.bar.setValue(int(snapshot.ram_percent))
        if self.ram_card.sparkline:
            self.ram_card.sparkline.push_value(snapshot.ram_percent)

        self.disk_card.value_lbl.setText(f"{snapshot.disk_percent:.1f}%")
        self.disk_card.sub_lbl.setText(
            f"{snapshot.disk_used_gb:.1f} GB used of {snapshot.disk_total_gb:.1f} GB"
        )
        self.disk_card.bar.setValue(int(snapshot.disk_percent))

        self.proc_card.value_lbl.setText(str(snapshot.total_processes))
        self.proc_card.sub_lbl.setText(
            f"Third-Party: {snapshot.third_party_count}  |  Approved Apps: {approved_count}"
        )
        pct_third = int((snapshot.third_party_count / max(1, snapshot.total_processes)) * 100)
        self.proc_card.bar.setValue(pct_third)

        if self._last_auto_enabled != auto_enabled:
            self._last_auto_enabled = auto_enabled
            if auto_enabled:
                self.auto_badge.setText("Auto-Cleaner: ON (Approved Apps Only)")
                self.auto_badge.setStyleSheet(
                    "padding: 5px 12px; border-radius: 12px; background-color: #065F46; color: #A7F3D0; font-weight: 600;"
                )
            else:
                self.auto_badge.setText("Auto-Cleaner: OFF")
                self.auto_badge.setStyleSheet(
                    "padding: 5px 12px; border-radius: 12px; background-color: #272D3A; color: #9CA3AF; font-weight: 600;"
                )

    def update_recent_history(self, records: List[Dict[str, Any]]) -> None:
        subset = records[:8]
        self.recent_table.setRowCount(len(subset))
        for row_idx, rec in enumerate(subset):
            ts = str(rec.get("timestamp", ""))[:19].replace("T", " ")
            self.recent_table.setItem(row_idx, 0, QTableWidgetItem(ts))
            self.recent_table.setItem(row_idx, 1, QTableWidgetItem(str(rec.get("action_type", ""))))
            self.recent_table.setItem(row_idx, 2, QTableWidgetItem(str(rec.get("process_name", ""))))
            pid_val = rec.get("pid")
            self.recent_table.setItem(row_idx, 3, QTableWidgetItem(str(pid_val) if pid_val else "-"))
            self.recent_table.setItem(row_idx, 4, QTableWidgetItem(str(rec.get("result", ""))))
