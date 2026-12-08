"""High-performance Windows process & system scanner with static metadata caching."""
from dataclasses import dataclass
import logging
import os
import time
from typing import Dict, List, Set, Tuple

import psutil

from leo_cleaner.process_classifier import ProcessClassifier
from leo_cleaner.safety import SafetyVerdict, normalize_win_path

logger = logging.getLogger(__name__)


@dataclass
class ProcessInfo:
    pid: int
    name: str
    cpu_percent: float
    ram_percent: float
    ram_mb: float
    username: str
    status: str
    exe_path: str
    is_protected: bool
    classification: str
    classification_reason: str
    is_approved: bool = False


@dataclass
class SystemSnapshot:
    timestamp: float
    cpu_percent: float
    ram_percent: float
    ram_used_gb: float
    ram_total_gb: float
    disk_percent: float
    disk_used_gb: float
    disk_total_gb: float
    total_processes: int
    third_party_count: int
    processes: List[ProcessInfo]


@dataclass(frozen=True)
class _CachedStaticProc:
    create_time: float
    name: str
    exe_path: str
    norm_path: str
    username: str
    verdict: SafetyVerdict


class ProcessMonitor:
    """Enumerates processes with minimal Windows API overhead by caching static per-PID fields."""

    def __init__(self, classifier: ProcessClassifier) -> None:
        self.classifier = classifier
        self._cpu_count = max(1, psutil.cpu_count(logical=True) or 1)
        self._prev_cpu_times: Dict[int, float] = {}
        self._prev_sample_time: float = 0.0
        self._static_cache: Dict[int, _CachedStaticProc] = {}
        self._last_disk_check: float = 0.0
        self._cached_disk: Tuple[float, float, float] = (0.0, 0.0, 0.0)
        psutil.cpu_percent(interval=None)

    def _get_disk_metrics(self, now: float) -> Tuple[float, float, float]:
        if (now - self._last_disk_check) < 15.0 and self._last_disk_check > 0:
            return self._cached_disk
        sys_drive = os.environ.get("SystemDrive", "C:") + "\\"
        try:
            disk = psutil.disk_usage(sys_drive)
            self._cached_disk = (
                round(float(disk.percent), 1),
                round(disk.used / (1024 ** 3), 1),
                round(disk.total / (1024 ** 3), 1),
            )
            self._last_disk_check = now
        except Exception:
            pass
        return self._cached_disk

    def collect_snapshot(self, approved_paths: Set[str]) -> SystemSnapshot:
        now = time.monotonic()
        elapsed = now - self._prev_sample_time if self._prev_sample_time > 0 else 0.0

        sys_cpu = float(psutil.cpu_percent(interval=None))
        vm = psutil.virtual_memory()
        ram_total_bytes = max(1, vm.total)
        ram_total_gb = vm.total / (1024 ** 3)
        ram_used_gb = vm.used / (1024 ** 3)
        ram_percent = float(vm.percent)

        disk_percent, disk_used_gb, disk_total_gb = self._get_disk_metrics(now)

        new_cpu_times: Dict[int, float] = {}
        seen_pids: Set[int] = set()
        processes: List[ProcessInfo] = []
        third_party_count = 0

        fast_attrs = ["pid", "create_time", "status", "memory_info", "cpu_times"]
        for proc in psutil.process_iter(attrs=fast_attrs, ad_value=None):
            try:
                info = proc.info
                pid = int(info.get("pid") or 0)
                seen_pids.add(pid)
                create_time = float(info.get("create_time") or 0.0)

                cached = self._static_cache.get(pid)
                if cached is None or abs(cached.create_time - create_time) > 0.01:
                    try:
                        name = proc.name() or f"PID {pid}"
                    except (psutil.AccessDenied, psutil.NoSuchProcess):
                        name = f"PID {pid}"
                    try:
                        exe_path = proc.exe() or ""
                    except (psutil.AccessDenied, psutil.NoSuchProcess, OSError):
                        exe_path = ""
                    try:
                        username = proc.username() or "Restricted / System"
                    except (psutil.AccessDenied, psutil.NoSuchProcess, OSError):
                        username = "Restricted / System"

                    cmdline = None
                    if name.lower() in ("python.exe", "pythonw.exe", "cmd.exe", "powershell.exe", "pwsh.exe"):
                        try:
                            cmdline = proc.cmdline()
                        except (psutil.AccessDenied, psutil.NoSuchProcess, OSError):
                            cmdline = None

                    verdict = self.classifier.classify(pid, name, exe_path, username, cmdline=cmdline)
                    cached = _CachedStaticProc(
                        create_time=create_time,
                        name=name,
                        exe_path=exe_path,
                        norm_path=normalize_win_path(exe_path),
                        username=username,
                        verdict=verdict,
                    )
                    self._static_cache[pid] = cached

                status = str(info.get("status") or "running")
                mem_info = info.get("memory_info")
                rss = mem_info.rss if mem_info else 0
                ram_mb = rss / (1024 ** 2)
                ram_pct = (rss / ram_total_bytes) * 100.0

                cpu_times = info.get("cpu_times")
                cpu_pct = 0.0
                if cpu_times is not None:
                    total_proc_time = float(getattr(cpu_times, "user", 0.0) + getattr(cpu_times, "system", 0.0))
                    new_cpu_times[pid] = total_proc_time
                    if elapsed > 0.05 and pid in self._prev_cpu_times:
                        delta = max(0.0, total_proc_time - self._prev_cpu_times[pid])
                        cpu_pct = min(100.0, (delta / elapsed / self._cpu_count) * 100.0)

                verdict = cached.verdict
                is_approved = (
                    (not verdict.is_protected)
                    and bool(cached.norm_path)
                    and (cached.norm_path in approved_paths)
                )

                if not verdict.is_protected:
                    third_party_count += 1

                processes.append(
                    ProcessInfo(
                        pid=pid,
                        name=cached.name,
                        cpu_percent=round(cpu_pct, 1),
                        ram_percent=round(ram_pct, 1),
                        ram_mb=round(ram_mb, 1),
                        username=cached.username,
                        status=status,
                        exe_path=cached.exe_path,
                        is_protected=verdict.is_protected,
                        classification=verdict.classification,
                        classification_reason=verdict.reason,
                        is_approved=is_approved,
                    )
                )
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
            except Exception as exc:
                logger.debug("Skipping process due to read error: %s", exc)
                continue

        if len(self._static_cache) > len(seen_pids):
            stale_pids = [p for p in self._static_cache if p not in seen_pids]
            for p in stale_pids:
                self._static_cache.pop(p, None)

        self._prev_cpu_times = new_cpu_times
        self._prev_sample_time = now

        return SystemSnapshot(
            timestamp=now,
            cpu_percent=round(sys_cpu, 1),
            ram_percent=round(ram_percent, 1),
            ram_used_gb=round(ram_used_gb, 2),
            ram_total_gb=round(ram_total_gb, 2),
            disk_percent=disk_percent,
            disk_used_gb=disk_used_gb,
            disk_total_gb=disk_total_gb,
            total_processes=len(processes),
            third_party_count=third_party_count,
            processes=processes,
        )
