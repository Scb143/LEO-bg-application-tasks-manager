"""Intelligent Automatic Cleaner engine for explicitly user-approved applications."""
import logging
import time
from typing import Dict, List, Optional

from leo_cleaner.database import DatabaseManager
from leo_cleaner.process_classifier import ProcessClassifier
from leo_cleaner.process_manager import ProcessManager, TerminationResult
from leo_cleaner.process_monitor import ProcessInfo
from leo_cleaner.safety import normalize_win_path
from leo_cleaner.settings_manager import SettingsManager

logger = logging.getLogger(__name__)


class AutomaticCleanerEngine:
    """Evaluates approved third-party applications against sustained CPU/RAM thresholds and cooldowns."""

    def __init__(
        self,
        settings_manager: SettingsManager,
        db_manager: DatabaseManager,
        classifier: ProcessClassifier,
        process_manager: ProcessManager,
    ) -> None:
        self.settings = settings_manager
        self.db = db_manager
        self.classifier = classifier
        self.process_manager = process_manager

        self._exceeded_since: Dict[tuple, float] = {}
        self._last_action_by_path: Dict[str, float] = {}

    def reset_tracking(self) -> None:
        self._exceeded_since.clear()

    def evaluate_and_clean(
        self,
        processes: List[ProcessInfo],
        now: Optional[float] = None,
    ) -> List[TerminationResult]:
        current_time = time.monotonic() if now is None else float(now)

        if not bool(self.settings.get("auto_clean_enabled", False)):
            self._exceeded_since.clear()
            return []

        approved_paths = self.db.get_approved_paths_set()
        if not approved_paths:
            self._exceeded_since.clear()
            return []

        cpu_threshold = float(self.settings.get("cpu_threshold_percent", 85.0))
        ram_threshold = float(self.settings.get("ram_threshold_percent", 85.0))
        sustained_sec = max(1.0, float(self.settings.get("sustained_duration_sec", 20)))
        cooldown_sec = max(1.0, float(self.settings.get("cooldown_sec", 300)))

        results: List[TerminationResult] = []
        active_keys = set()

        for proc in processes:
            # Never touch LEO Windows Cleaner's own tasks
            if self.classifier.is_self_process(proc.pid, proc.name, proc.exe_path):
                continue

            norm_path = normalize_win_path(proc.exe_path)
            if not norm_path or norm_path not in approved_paths:
                continue

            verdict = self.classifier.classify(proc.pid, proc.name, proc.exe_path, proc.username)
            if verdict.is_protected:
                continue

            key = (proc.pid, norm_path)
            active_keys.add(key)

            exceeded = (proc.cpu_percent >= cpu_threshold) or (proc.ram_percent >= ram_threshold)
            if not exceeded:
                self._exceeded_since.pop(key, None)
                continue

            first_exceeded = self._exceeded_since.get(key)
            if first_exceeded is None:
                self._exceeded_since[key] = current_time
                continue

            duration = current_time - first_exceeded
            if duration < sustained_sec:
                continue

            last_action = self._last_action_by_path.get(norm_path)
            if last_action is not None and (current_time - last_action) < cooldown_sec:
                continue

            logger.info(
                "Automatic Cleaner triggering graceful termination for approved app %s (PID %s): "
                "CPU=%.1f%%, RAM=%.1f%%, sustained=%.1fs",
                proc.name,
                proc.pid,
                proc.cpu_percent,
                proc.ram_percent,
                duration,
            )
            self._last_action_by_path[norm_path] = current_time
            self._exceeded_since.pop(key, None)

            res = self.process_manager.terminate_process(
                proc,
                source="Automatic Cleaner",
            )
            results.append(res)

        stale_keys = [k for k in self._exceeded_since if k not in active_keys]
        for k in stale_keys:
            self._exceeded_since.pop(k, None)

        return results
