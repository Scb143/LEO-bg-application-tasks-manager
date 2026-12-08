"""Graceful process termination with strict self-protection and Windows safety verification."""
from dataclasses import dataclass
import logging
import threading
from typing import List, Set

import psutil

from leo_cleaner.history_manager import HistoryManager
from leo_cleaner.process_classifier import ProcessClassifier
from leo_cleaner.process_monitor import ProcessInfo

logger = logging.getLogger(__name__)


@dataclass
class TerminationResult:
    pid: int
    name: str
    exe_path: str
    success: bool
    status: str
    message: str


class ProcessManager:
    """Performs graceful termination (never force-kills automatically) after re-verifying protection rules."""

    def __init__(
        self,
        classifier: ProcessClassifier,
        history_manager: HistoryManager,
        graceful_timeout_sec: float = 3.5,
    ) -> None:
        self.classifier = classifier
        self.history = history_manager
        self.graceful_timeout_sec = graceful_timeout_sec
        self._active_pids: Set[int] = set()
        self._lock = threading.Lock()

    def _check_live_safety(self, proc_info: ProcessInfo) -> tuple[bool, str]:
        """Re-evaluates protection rules against both cached info and live OS process metadata."""
        verdict = self.classifier.classify(
            proc_info.pid,
            proc_info.name,
            proc_info.exe_path,
            proc_info.username,
        )
        if verdict.is_protected:
            return True, verdict.reason

        try:
            live_proc = psutil.Process(proc_info.pid)
            live_name = live_proc.name()
            try:
                live_exe = live_proc.exe() or proc_info.exe_path
            except (psutil.AccessDenied, psutil.NoSuchProcess, OSError):
                live_exe = proc_info.exe_path
            try:
                live_cmd = live_proc.cmdline()
            except (psutil.AccessDenied, psutil.NoSuchProcess, OSError):
                live_cmd = None

            live_verdict = self.classifier.classify(
                proc_info.pid,
                live_name,
                live_exe,
                proc_info.username,
                cmdline=live_cmd,
            )
            if live_verdict.is_protected:
                return True, live_verdict.reason
        except psutil.NoSuchProcess:
            pass
        except psutil.AccessDenied:
            return True, "Access denied while verifying live process safety; protected conservatively."

        return False, ""

    def terminate_process(
        self,
        proc_info: ProcessInfo,
        source: str = "Manual Termination",
    ) -> TerminationResult:
        with self._lock:
            if proc_info.pid in self._active_pids:
                return TerminationResult(
                    pid=proc_info.pid,
                    name=proc_info.name,
                    exe_path=proc_info.exe_path,
                    success=False,
                    status="Skipped",
                    message="Termination already in progress for this PID.",
                )
            self._active_pids.add(proc_info.pid)

        try:
            blocked, reason = self._check_live_safety(proc_info)
            if blocked:
                msg = f"Blocked by safety rules: {reason}"
                self.history.record(
                    action_type=source,
                    process_name=proc_info.name,
                    pid=proc_info.pid,
                    exe_path=proc_info.exe_path,
                    result="Blocked",
                    details=msg,
                )
                return TerminationResult(
                    pid=proc_info.pid,
                    name=proc_info.name,
                    exe_path=proc_info.exe_path,
                    success=False,
                    status="Blocked",
                    message=msg,
                )

            try:
                proc = psutil.Process(proc_info.pid)
                live_name = proc.name()
                if live_name.lower() != proc_info.name.lower():
                    msg = f"PID recycled by OS (expected {proc_info.name}, found {live_name})."
                    self.history.record(
                        action_type=source,
                        process_name=proc_info.name,
                        pid=proc_info.pid,
                        exe_path=proc_info.exe_path,
                        result="Aborted",
                        details=msg,
                    )
                    return TerminationResult(
                        pid=proc_info.pid,
                        name=proc_info.name,
                        exe_path=proc_info.exe_path,
                        success=False,
                        status="Aborted",
                        message=msg,
                    )

                proc.terminate()
                proc.wait(timeout=self.graceful_timeout_sec)

                msg = "Process exited gracefully."
                self.history.record(
                    action_type=source,
                    process_name=proc_info.name,
                    pid=proc_info.pid,
                    exe_path=proc_info.exe_path,
                    result="Terminated",
                    details=msg,
                )
                return TerminationResult(
                    pid=proc_info.pid,
                    name=proc_info.name,
                    exe_path=proc_info.exe_path,
                    success=True,
                    status="Terminated",
                    message=msg,
                )

            except psutil.NoSuchProcess:
                msg = "Process already exited before termination completed."
                self.history.record(
                    action_type=source,
                    process_name=proc_info.name,
                    pid=proc_info.pid,
                    exe_path=proc_info.exe_path,
                    result="Already Exited",
                    details=msg,
                )
                return TerminationResult(
                    pid=proc_info.pid,
                    name=proc_info.name,
                    exe_path=proc_info.exe_path,
                    success=True,
                    status="Already Exited",
                    message=msg,
                )

            except psutil.TimeoutExpired:
                msg = (
                    f"Graceful termination signal sent, but process did not exit within "
                    f"{self.graceful_timeout_sec:.1f}s (never force-killed automatically)."
                )
                self.history.record(
                    action_type=source,
                    process_name=proc_info.name,
                    pid=proc_info.pid,
                    exe_path=proc_info.exe_path,
                    result="Timeout",
                    details=msg,
                )
                return TerminationResult(
                    pid=proc_info.pid,
                    name=proc_info.name,
                    exe_path=proc_info.exe_path,
                    success=False,
                    status="Timeout",
                    message=msg,
                )

            except psutil.AccessDenied:
                msg = "Access denied by Windows permissions (elevation required or protected handle)."
                self.history.record(
                    action_type=source,
                    process_name=proc_info.name,
                    pid=proc_info.pid,
                    exe_path=proc_info.exe_path,
                    result="Access Denied",
                    details=msg,
                )
                return TerminationResult(
                    pid=proc_info.pid,
                    name=proc_info.name,
                    exe_path=proc_info.exe_path,
                    success=False,
                    status="Access Denied",
                    message=msg,
                )

            except Exception as exc:
                msg = f"Unexpected termination error: {exc}"
                logger.exception("Error terminating %s (PID %s)", proc_info.name, proc_info.pid)
                self.history.record(
                    action_type=source,
                    process_name=proc_info.name,
                    pid=proc_info.pid,
                    exe_path=proc_info.exe_path,
                    result="Error",
                    details=msg,
                )
                return TerminationResult(
                    pid=proc_info.pid,
                    name=proc_info.name,
                    exe_path=proc_info.exe_path,
                    success=False,
                    status="Error",
                    message=msg,
                )
        finally:
            with self._lock:
                self._active_pids.discard(proc_info.pid)

    def terminate_multiple(
        self,
        processes: List[ProcessInfo],
        source: str = "Manual Termination",
    ) -> List[TerminationResult]:
        pending: List[tuple[ProcessInfo, psutil.Process]] = []
        results: List[TerminationResult] = []

        for proc_info in processes:
            blocked, reason = self._check_live_safety(proc_info)
            if blocked:
                msg = f"Blocked by safety rules: {reason}"
                self.history.record(
                    action_type=source,
                    process_name=proc_info.name,
                    pid=proc_info.pid,
                    exe_path=proc_info.exe_path,
                    result="Blocked",
                    details=msg,
                )
                results.append(
                    TerminationResult(
                        pid=proc_info.pid,
                        name=proc_info.name,
                        exe_path=proc_info.exe_path,
                        success=False,
                        status="Blocked",
                        message=msg,
                    )
                )
                continue

            try:
                proc = psutil.Process(proc_info.pid)
                if proc.name().lower() != proc_info.name.lower():
                    msg = "PID recycled by OS before termination."
                    self.history.record(
                        action_type=source,
                        process_name=proc_info.name,
                        pid=proc_info.pid,
                        exe_path=proc_info.exe_path,
                        result="Aborted",
                        details=msg,
                    )
                    results.append(
                        TerminationResult(
                            pid=proc_info.pid,
                            name=proc_info.name,
                            exe_path=proc_info.exe_path,
                            success=False,
                            status="Aborted",
                            message=msg,
                        )
                    )
                    continue
                proc.terminate()
                pending.append((proc_info, proc))
            except psutil.NoSuchProcess:
                msg = "Process already exited."
                self.history.record(
                    action_type=source,
                    process_name=proc_info.name,
                    pid=proc_info.pid,
                    exe_path=proc_info.exe_path,
                    result="Already Exited",
                    details=msg,
                )
                results.append(
                    TerminationResult(
                        pid=proc_info.pid,
                        name=proc_info.name,
                        exe_path=proc_info.exe_path,
                        success=True,
                        status="Already Exited",
                        message=msg,
                    )
                )
            except psutil.AccessDenied:
                msg = "Access denied by Windows permissions."
                self.history.record(
                    action_type=source,
                    process_name=proc_info.name,
                    pid=proc_info.pid,
                    exe_path=proc_info.exe_path,
                    result="Access Denied",
                    details=msg,
                )
                results.append(
                    TerminationResult(
                        pid=proc_info.pid,
                        name=proc_info.name,
                        exe_path=proc_info.exe_path,
                        success=False,
                        status="Access Denied",
                        message=msg,
                    )
                )
            except Exception as exc:
                msg = f"Unexpected error: {exc}"
                self.history.record(
                    action_type=source,
                    process_name=proc_info.name,
                    pid=proc_info.pid,
                    exe_path=proc_info.exe_path,
                    result="Error",
                    details=msg,
                )
                results.append(
                    TerminationResult(
                        pid=proc_info.pid,
                        name=proc_info.name,
                        exe_path=proc_info.exe_path,
                        success=False,
                        status="Error",
                        message=msg,
                    )
                )

        if pending:
            procs_only = [p for _, p in pending]
            gone, _alive = psutil.wait_procs(procs_only, timeout=self.graceful_timeout_sec)
            gone_pids = {p.pid for p in gone}

            for proc_info, _ in pending:
                if proc_info.pid in gone_pids:
                    msg = "Process exited gracefully."
                    self.history.record(
                        action_type=source,
                        process_name=proc_info.name,
                        pid=proc_info.pid,
                        exe_path=proc_info.exe_path,
                        result="Terminated",
                        details=msg,
                    )
                    results.append(
                        TerminationResult(
                            pid=proc_info.pid,
                            name=proc_info.name,
                            exe_path=proc_info.exe_path,
                            success=True,
                            status="Terminated",
                            message=msg,
                        )
                    )
                else:
                    msg = (
                        f"Graceful termination signal sent, but process did not exit within "
                        f"{self.graceful_timeout_sec:.1f}s (never force-killed automatically)."
                    )
                    self.history.record(
                        action_type=source,
                        process_name=proc_info.name,
                        pid=proc_info.pid,
                        exe_path=proc_info.exe_path,
                        result="Timeout",
                        details=msg,
                    )
                    results.append(
                        TerminationResult(
                            pid=proc_info.pid,
                            name=proc_info.name,
                            exe_path=proc_info.exe_path,
                            success=False,
                            status="Timeout",
                            message=msg,
                        )
                    )

        return results
