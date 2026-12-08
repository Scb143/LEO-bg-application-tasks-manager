"""Background QObject workers so scans, inspections, and terminations never block the GUI."""
import logging
import threading
from typing import List

from PySide6.QtCore import QObject, QThread, Signal, Slot

from leo_cleaner.automatic_cleaner import AutomaticCleanerEngine
from leo_cleaner.database import DatabaseManager
from leo_cleaner.process_manager import ProcessManager, TerminationResult
from leo_cleaner.process_monitor import ProcessInfo, ProcessMonitor, SystemSnapshot
from leo_cleaner.services_manager import ServicesManager, WindowsServiceInfo
from leo_cleaner.startup_manager import StartupEntry, StartupManager

logger = logging.getLogger(__name__)


class MonitoringWorker(QObject):
    snapshot_ready = Signal(object, list, int)
    scan_error = Signal(str)

    def __init__(
        self,
        monitor: ProcessMonitor,
        db_manager: DatabaseManager,
        auto_cleaner: AutomaticCleanerEngine,
    ) -> None:
        super().__init__()
        self.monitor = monitor
        self.db = db_manager
        self.auto_cleaner = auto_cleaner
        self._busy = threading.Lock()

    @Slot()
    def run_scan(self) -> None:
        if not self._busy.acquire(blocking=False):
            return
        try:
            approved_paths = self.db.get_approved_paths_set()
            snapshot: SystemSnapshot = self.monitor.collect_snapshot(approved_paths)
            auto_results: List[TerminationResult] = self.auto_cleaner.evaluate_and_clean(
                snapshot.processes
            )
            self.snapshot_ready.emit(snapshot, auto_results, len(approved_paths))
        except Exception as exc:
            logger.exception("Background monitoring scan failed")
            self.scan_error.emit(str(exc))
        finally:
            self._busy.release()


class TerminationWorker(QObject):
    """Executes manual multi-process graceful terminations off the GUI thread."""

    finished = Signal(list)

    def __init__(self, process_manager: ProcessManager) -> None:
        super().__init__()
        self.process_manager = process_manager

    @Slot(list)
    def terminate_targets(self, targets: List[ProcessInfo]) -> None:
        results = self.process_manager.terminate_multiple(targets, source="Manual Termination")
        self.finished.emit(results)


class InspectionWorker(QObject):
    startup_loaded = Signal(list)
    services_loaded = Signal(list, str)

    def __init__(self) -> None:
        super().__init__()
        self.startup_manager = StartupManager()
        self.services_manager = ServicesManager()

    @Slot()
    def load_startup(self) -> None:
        entries: List[StartupEntry] = self.startup_manager.list_startup_entries()
        self.startup_loaded.emit(entries)

    @Slot()
    def load_services(self) -> None:
        services: List[WindowsServiceInfo]
        err: str
        services, err = self.services_manager.list_services()
        self.services_loaded.emit(services, err)


def start_worker_thread(worker: QObject) -> QThread:
    thread = QThread()
    worker.moveToThread(thread)
    thread.start()
    return thread
