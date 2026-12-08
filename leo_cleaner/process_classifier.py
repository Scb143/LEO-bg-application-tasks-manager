"""Cached process classification wrapper around ProcessSafetyGuard."""
from typing import Dict, Optional, Sequence, Tuple

from leo_cleaner.safety import ProcessSafetyGuard, SafetyVerdict, normalize_win_path


class ProcessClassifier:
    """Caches safety verdicts by (normalized_path, process_name, username) to reduce CPU overhead."""

    def __init__(self) -> None:
        self._guard = ProcessSafetyGuard()
        self._cache: Dict[Tuple[str, str, str], SafetyVerdict] = {}

    def is_self_process(
        self,
        pid: int,
        name: str = "",
        exe_path: str = "",
        cmdline: Optional[Sequence[str]] = None,
    ) -> bool:
        return self._guard.is_self_process(pid=pid, name=name, exe_path=exe_path, cmdline=cmdline)

    def classify(
        self,
        pid: int,
        name: str,
        exe_path: str,
        username: str = "",
        cmdline: Optional[Sequence[str]] = None,
    ) -> SafetyVerdict:
        # Always evaluate PID-specific or command-line self checks dynamically
        if (
            pid in (0, 4)
            or self._guard.is_self_process(pid=pid, name=name, exe_path=exe_path, cmdline=cmdline)
        ):
            return self._guard.evaluate(pid, name, exe_path, username, cmdline=cmdline)

        key = (
            normalize_win_path(exe_path),
            (name or "").strip().lower(),
            (username or "").strip().lower(),
        )
        cached = self._cache.get(key)
        if cached is not None:
            return cached

        verdict = self._guard.evaluate(pid, name, exe_path, username, cmdline=cmdline)
        if len(self._cache) > 4096:
            self._cache.clear()
        self._cache[key] = verdict
        return verdict

    def clear_cache(self) -> None:
        self._cache.clear()
