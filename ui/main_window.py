"""Main application window with explicit Exit LEO Cleaner button and self-process isolation."""
import logging
from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import QEvent, QMetaObject, Qt, QTimer, Slot
from PySide6.QtGui import QAction, QCloseEvent, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from leo_cleaner.automatic_cleaner import AutomaticCleanerEngine
from leo_cleaner.database import DatabaseManager
from leo_cleaner.history_manager import HistoryManager
from leo_cleaner.process_classifier import ProcessClassifier
from leo_cleaner.process_manager import ProcessManager, TerminationResult
from leo_cleaner.process_monitor import ProcessInfo, ProcessMonitor, SystemSnapshot
from leo_cleaner.settings_manager import SettingsManager
from leo_cleaner.workers import (
    InspectionWorker,
    MonitoringWorker,
    TerminationWorker,
    start_worker_thread,
)
from ui.automatic_cleaner_page import AutomaticCleanerPage
from ui.dashboard import DashboardPage
from ui.dialogs import ConfirmTerminationDialog, TerminationResultsDialog
from ui.history_page import HistoryPage
from ui.process_page import ProcessPage
from ui.services_page import ServicesPage
from ui.settings_page import SettingsPage
from ui.startup_page import StartupPage
from ui.styles import DARK_STYLESHEET, LIGHT_STYLESHEET

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    def __init__(
        self,
        settings_manager: SettingsManager,
        db_manager: DatabaseManager,
        history_manager: HistoryManager,
        icon_path: Optional[Path] = None,
    ) -> None:
        super().__init__()
        self.settings = settings_manager
        self.db = db_manager
        self.history = history_manager
        self.icon_path = icon_path
        self._explicit_exit_requested: bool = False

        self.setWindowTitle("LEO Windows Cleaner")
        self.resize(1240, 780)
        self.setMinimumSize(1020, 660)

        self.classifier = ProcessClassifier()
        self.monitor = ProcessMonitor(self.classifier)
        self.process_manager = ProcessManager(self.classifier, self.history)
        self.auto_cleaner = AutomaticCleanerEngine(
            settings_manager=self.settings,
            db_manager=self.db,
            classifier=self.classifier,
            process_manager=self.process_manager,
        )

        self._build_ui()
        self._apply_theme(str(self.settings.get("theme", "dark")))
        self._setup_tray()

        self.monitor_worker = MonitoringWorker(
            monitor=self.monitor,
            db_manager=self.db,
            auto_cleaner=self.auto_cleaner,
        )
        self.monitor_thread = start_worker_thread(self.monitor_worker)
        self.monitor_worker.snapshot_ready.connect(self._on_snapshot_ready)
        self.monitor_worker.scan_error.connect(self._on_scan_error)

        self.termination_worker = TerminationWorker(self.process_manager)
        self.termination_thread = start_worker_thread(self.termination_worker)
        self.termination_worker.finished.connect(self._on_manual_termination_finished)

        self.inspection_worker = InspectionWorker()
        self.inspection_thread = start_worker_thread(self.inspection_worker)
        self.inspection_worker.startup_loaded.connect(self.startup_page.set_entries)
        self.inspection_worker.services_loaded.connect(self.services_page.set_services)

        self.scan_timer = QTimer(self)
        self.scan_timer.timeout.connect(self._trigger_scan)
        self._update_timer_interval()
        self.scan_timer.start()

        self._refresh_approved_and_history()
        QTimer.singleShot(120, self._trigger_scan)
        QTimer.singleShot(400, self._trigger_startup_refresh)
        QTimer.singleShot(650, self._trigger_services_refresh)

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(235)
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(14, 20, 14, 20)
        sb_layout.setSpacing(6)

        app_title = QLabel("LEO Windows Cleaner")
        app_title.setObjectName("AppTitle")
        sb_layout.addWidget(app_title)

        app_sub = QLabel("Windows 11 Process & System Guard")
        app_sub.setObjectName("AppSubtitle")
        sb_layout.addWidget(app_sub)
        sb_layout.addSpacing(14)

        self.nav_buttons: List[QPushButton] = []
        nav_items = [
            "Overview Dashboard",
            "Process Manager",
            "Automatic Cleaner",
            "Startup Manager",
            "Services Inspector",
            "Activity History",
            "Settings",
        ]
        for idx, label in enumerate(nav_items):
            btn = QPushButton(label)
            btn.setObjectName("NavButton")
            btn.setProperty("active", idx == 0)
            btn.clicked.connect(lambda checked=False, i=idx: self._switch_page(i))
            sb_layout.addWidget(btn)
            self.nav_buttons.append(btn)

        sb_layout.addStretch()

        self.scan_now_btn = QPushButton("Scan Now")
        self.scan_now_btn.setObjectName("PrimaryButton")
        self.scan_now_btn.clicked.connect(self._trigger_scan)
        sb_layout.addWidget(self.scan_now_btn)

        sb_layout.addSpacing(4)

        # Dedicated button to explicitly close LEO Windows Cleaner and stop all its background tasks
        self.exit_app_btn = QPushButton("Exit LEO Cleaner")
        self.exit_app_btn.setObjectName("ExitAppButton")
        self.exit_app_btn.setToolTip(
            "Stop LEO Windows Cleaner background workers and exit the application completely."
        )
        self.exit_app_btn.clicked.connect(self._request_explicit_exit)
        sb_layout.addWidget(self.exit_app_btn)

        main_layout.addWidget(sidebar)

        self.stack = QStackedWidget()
        self.dashboard_page = DashboardPage()
        self.process_page = ProcessPage()
        self.auto_cleaner_page = AutomaticCleanerPage(self.settings)
        self.startup_page = StartupPage()
        self.services_page = ServicesPage()
        self.history_page = HistoryPage()
        self.settings_page = SettingsPage(self.settings)

        self.stack.addWidget(self.dashboard_page)
        self.stack.addWidget(self.process_page)
        self.stack.addWidget(self.auto_cleaner_page)
        self.stack.addWidget(self.startup_page)
        self.stack.addWidget(self.services_page)
        self.stack.addWidget(self.history_page)
        self.stack.addWidget(self.settings_page)
        main_layout.addWidget(self.stack, stretch=1)

        self.process_page.terminate_requested.connect(self._handle_manual_termination)
        self.process_page.approve_requested.connect(self._handle_process_approvals)

        self.auto_cleaner_page.rules_updated.connect(self._on_rules_updated)
        self.auto_cleaner_page.approve_manual_path.connect(self._handle_manual_path_approval)
        self.auto_cleaner_page.revoke_path.connect(self._handle_revoke_approval)

        self.startup_page.refresh_requested.connect(self._trigger_startup_refresh)
        self.services_page.refresh_requested.connect(self._trigger_services_refresh)

        self.history_page.reload_requested.connect(self._refresh_approved_and_history)
        self.history_page.clear_requested.connect(self._clear_history)

        self.settings_page.settings_saved.connect(self._on_settings_saved)
        self.settings_page.theme_changed.connect(self._apply_theme)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage(
            "Ready — LEO Windows Cleaner tasks stay active until you click 'Exit LEO Cleaner'."
        )

    def _switch_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self.nav_buttons):
            btn.setProperty("active", i == index)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _apply_theme(self, theme: str) -> None:
        app = QApplication.instance()
        if not app:
            return
        if theme.lower() == "light":
            app.setStyleSheet(LIGHT_STYLESHEET)
        else:
            app.setStyleSheet(DARK_STYLESHEET)

    def _setup_tray(self) -> None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            self.tray_icon = None
            return
        icon = QIcon(str(self.icon_path)) if self.icon_path else self.style().standardIcon(
            self.style().StandardPixmap.SP_ComputerIcon
        )
        self.tray_icon = QSystemTrayIcon(icon, self)
        self.tray_icon.setToolTip("LEO Windows Cleaner (Active)")

        menu = QMenu()
        open_act = QAction("Open LEO Windows Cleaner", self)
        open_act.triggered.connect(self._restore_from_tray)
        menu.addAction(open_act)

        scan_act = QAction("Scan Processes Now", self)
        scan_act.triggered.connect(self._trigger_scan)
        menu.addAction(scan_act)

        menu.addSeparator()
        exit_act = QAction("Exit LEO Cleaner", self)
        exit_act.triggered.connect(self._request_explicit_exit)
        menu.addAction(exit_act)

        self.tray_icon.setContextMenu(menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.show()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self._restore_from_tray()

    def _restore_from_tray(self) -> None:
        self.showNormal()
        self.activateWindow()
        self._update_timer_interval()
        self._trigger_scan()

    def _update_timer_interval(self) -> None:
        is_hidden_or_min = self.isMinimized() or not self.isVisible()
        if is_hidden_or_min and bool(self.settings.get("pause_when_minimized", False)):
            self.scan_timer.stop()
            return
        if is_hidden_or_min:
            sec = float(self.settings.get("minimized_refresh_interval_sec", 8.0))
        else:
            sec = float(self.settings.get("refresh_interval_sec", 2.5))
        interval_ms = max(500, int(sec * 1000))
        self.scan_timer.setInterval(interval_ms)
        if not self.scan_timer.isActive():
            self.scan_timer.start()

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            self._update_timer_interval()

    def closeEvent(self, event: QCloseEvent) -> None:
        # Never end LEO Windows Cleaner tasks unless the user pressed Exit LEO Cleaner
        if self._explicit_exit_requested:
            self._shutdown_workers()
            if self.tray_icon:
                self.tray_icon.hide()
            event.accept()
            return

        if self.tray_icon:
            event.ignore()
            self.hide()
            self._update_timer_interval()
            self.tray_icon.showMessage(
                "LEO Windows Cleaner Still Running",
                "Background tasks remain active. Use 'Exit LEO Cleaner' to stop the application.",
                QSystemTrayIcon.MessageIcon.Information,
                2800,
            )
        else:
            # No system tray available: minimize instead of killing tasks without explicit Exit button
            event.ignore()
            self.showMinimized()
            self._update_timer_interval()

    def _request_explicit_exit(self) -> None:
        reply = QMessageBox.question(
            self,
            "Exit LEO Windows Cleaner",
            "Are you sure you want to stop all LEO Windows Cleaner background tasks and exit?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self._explicit_exit_requested = True
        self._shutdown_workers()
        if self.tray_icon:
            self.tray_icon.hide()
        QApplication.quit()

    def _shutdown_workers(self) -> None:
        self.scan_timer.stop()
        for thread in (self.monitor_thread, self.termination_thread, self.inspection_thread):
            if thread.isRunning():
                thread.quit()
                thread.wait(2500)

    def _trigger_scan(self) -> None:
        QMetaObject.invokeMethod(
            self.monitor_worker,
            "run_scan",
            Qt.ConnectionType.QueuedConnection,
        )

    def _trigger_startup_refresh(self) -> None:
        QMetaObject.invokeMethod(
            self.inspection_worker,
            "load_startup",
            Qt.ConnectionType.QueuedConnection,
        )

    def _trigger_services_refresh(self) -> None:
        QMetaObject.invokeMethod(
            self.inspection_worker,
            "load_services",
            Qt.ConnectionType.QueuedConnection,
        )

    @Slot(object, list, int)
    def _on_snapshot_ready(
        self,
        snapshot: SystemSnapshot,
        auto_results: List[TerminationResult],
        approved_count: int,
    ) -> None:
        auto_enabled = bool(self.settings.get("auto_clean_enabled", False))

        self.dashboard_page.update_snapshot(
            snapshot=snapshot,
            approved_count=approved_count,
            auto_enabled=auto_enabled,
        )
        self.process_page.update_processes(snapshot.processes)

        if auto_results:
            self._refresh_approved_and_history()
            terminated_names = [r.name for r in auto_results if r.success]
            if terminated_names and self.tray_icon:
                self.tray_icon.showMessage(
                    "LEO Automatic Cleaner",
                    f"Gracefully closed approved app(s): {', '.join(terminated_names)}",
                    QSystemTrayIcon.MessageIcon.Information,
                    3500,
                )

        self.status_bar.showMessage(
            f"CPU: {snapshot.cpu_percent:.1f}%  |  "
            f"RAM: {snapshot.ram_used_gb:.1f}/{snapshot.ram_total_gb:.1f} GB ({snapshot.ram_percent:.1f}%)  |  "
            f"Processes: {snapshot.total_processes} ({snapshot.third_party_count} third-party)  |  "
            f"Auto-Cleaner: {'ON' if auto_enabled else 'OFF'}"
        )

    @Slot(str)
    def _on_scan_error(self, error_msg: str) -> None:
        self.status_bar.showMessage(f"Monitoring warning: {error_msg}")

    def _handle_manual_termination(self, targets: List[ProcessInfo]) -> None:
        # Filter out any LEO Windows Cleaner task just in case
        safe_targets = [
            p for p in targets
            if not self.classifier.is_self_process(p.pid, p.name, p.exe_path)
        ]
        if not safe_targets:
            QMessageBox.information(
                self,
                "Protected Application Tasks",
                "LEO Windows Cleaner tasks cannot be ended here. Use the 'Exit LEO Cleaner' button to close the app.",
            )
            return

        dialog = ConfirmTerminationDialog(safe_targets, parent=self)
        if dialog.exec() != ConfirmTerminationDialog.DialogCode.Accepted:
            return

        self.process_page.set_termination_busy(True)
        self.status_bar.showMessage(
            f"Sending graceful termination signal to {len(safe_targets)} process(es)..."
        )
        QTimer.singleShot(0, lambda: self.termination_worker.terminate_targets(safe_targets))

    @Slot(list)
    def _on_manual_termination_finished(self, results: List[TerminationResult]) -> None:
        self.process_page.set_termination_busy(False)
        self._refresh_approved_and_history()
        self._trigger_scan()

        summary_dlg = TerminationResultsDialog(results, parent=self)
        summary_dlg.exec()

    def _handle_process_approvals(self, targets: List[ProcessInfo]) -> None:
        added = 0
        for proc in targets:
            if self.classifier.is_self_process(proc.pid, proc.name, proc.exe_path):
                continue
            verdict = self.classifier.classify(proc.pid, proc.name, proc.exe_path, proc.username)
            if verdict.is_protected or not proc.exe_path:
                continue
            if self.db.approve_application(proc.exe_path, proc.name, notes="Approved via Process Manager"):
                self.history.record(
                    action_type="Application Approved",
                    process_name=proc.name,
                    pid=proc.pid,
                    exe_path=proc.exe_path,
                    result="Approved",
                    details="User approved executable path for Intelligent Automatic Cleaner.",
                )
                added += 1

        self._refresh_approved_and_history()
        self._trigger_scan()
        QMessageBox.information(
            self,
            "Approvals Updated",
            f"Approved {added} application(s) for Intelligent Automatic Cleaner.\n"
            "Note: Automatic cleaning remains inactive unless toggled ON in the Automatic Cleaner tab.",
        )

    def _handle_manual_path_approval(self, exe_path: str, app_name: str) -> None:
        verdict = self.classifier.classify(pid=-1, name=app_name, exe_path=exe_path, username="")
        if verdict.is_protected:
            QMessageBox.warning(
                self,
                "Protected Executable Blocked",
                f"Cannot approve '{app_name}' because it is protected by safety rules:\n{verdict.reason}",
            )
            return

        if self.db.approve_application(exe_path, app_name, notes="Approved via file browser"):
            self.history.record(
                action_type="Application Approved",
                process_name=app_name,
                pid=None,
                exe_path=exe_path,
                result="Approved",
                details="User approved executable path manually.",
            )
            self._refresh_approved_and_history()
            self._trigger_scan()

    def _handle_revoke_approval(self, exe_path: str) -> None:
        app_name = Path(exe_path).name
        if self.db.revoke_application(exe_path):
            self.history.record(
                action_type="Approval Revoked",
                process_name=app_name,
                pid=None,
                exe_path=exe_path,
                result="Revoked",
                details="User revoked automatic cleaner eligibility.",
            )
            self._refresh_approved_and_history()
            self._trigger_scan()

    def _on_rules_updated(self) -> None:
        self.auto_cleaner.reset_tracking()
        self._trigger_scan()

    def _on_settings_saved(self) -> None:
        self.auto_cleaner_page.load_from_settings()
        self._update_timer_interval()
        self._trigger_scan()

    def _refresh_approved_and_history(self) -> None:
        approved = self.db.list_approved_applications()
        self.auto_cleaner_page.update_approved_list(approved)

        records = self.history.fetch_recent(limit=int(self.settings.get("max_history_records", 500)))
        self.history_page.set_records(records)
        self.dashboard_page.update_recent_history(records)

    def _clear_history(self) -> None:
        self.history.clear()
        self._refresh_approved_and_history()
