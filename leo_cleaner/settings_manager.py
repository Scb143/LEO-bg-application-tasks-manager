"""Persistent JSON settings management."""
import json
import logging
from pathlib import Path
import threading
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

FALLBACK_DEFAULTS: Dict[str, Any] = {
    "refresh_interval_sec": 2.5,
    "minimized_refresh_interval_sec": 8.0,
    "pause_when_minimized": False,
    "auto_clean_enabled": False,
    "cpu_threshold_percent": 85.0,
    "ram_threshold_percent": 85.0,
    "sustained_duration_sec": 20,
    "cooldown_sec": 300,
    "theme": "dark",
    "minimize_to_tray": True,
    "start_minimized": False,
    "max_history_records": 500,
}


class SettingsManager:
    def __init__(
        self,
        settings_path: Path,
        default_settings_path: Optional[Path] = None,
    ) -> None:
        self.settings_path = Path(settings_path)
        self._lock = threading.RLock()
        self._defaults = self._load_defaults(default_settings_path)
        self._settings: Dict[str, Any] = dict(self._defaults)
        self.load()

    @staticmethod
    def _load_defaults(default_path: Optional[Path]) -> Dict[str, Any]:
        defaults = dict(FALLBACK_DEFAULTS)
        if default_path and default_path.exists():
            try:
                loaded = json.loads(default_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    defaults.update(loaded)
            except Exception as exc:
                logger.warning("Could not read default settings file: %s", exc)
        return defaults

    def load(self) -> Dict[str, Any]:
        with self._lock:
            self._settings = dict(self._defaults)
            if self.settings_path.exists():
                try:
                    data = json.loads(self.settings_path.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        self._settings.update(data)
                except Exception as exc:
                    logger.error("Failed to parse settings.json, restoring defaults: %s", exc)
                    self.save()
            else:
                self.save()
            return dict(self._settings)

    def save(self) -> None:
        with self._lock:
            self.settings_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = self.settings_path.with_suffix(".tmp")
            tmp_path.write_text(
                json.dumps(self._settings, indent=2, sort_keys=True),
                encoding="utf-8",
            )
            tmp_path.replace(self.settings_path)

    def get(self, key: str, default: Any = None) -> Any:
        with self._lock:
            return self._settings.get(key, default)

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._settings[key] = value
            self.save()

    def update(self, values: Dict[str, Any]) -> None:
        with self._lock:
            self._settings.update(values)
            self.save()

    def all(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._settings)

    def reset_to_defaults(self) -> None:
        with self._lock:
            self._settings = dict(self._defaults)
            self.save()
