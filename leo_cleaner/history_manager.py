"""High-level wrapper for logging and retrieving activity history."""
from typing import Any, Dict, List, Optional

from leo_cleaner.database import DatabaseManager
from leo_cleaner.settings_manager import SettingsManager


class HistoryManager:
    def __init__(self, db_manager: DatabaseManager, settings_manager: SettingsManager) -> None:
        self.db = db_manager
        self.settings = settings_manager

    def record(
        self,
        action_type: str,
        process_name: str,
        pid: Optional[int],
        exe_path: str,
        result: str,
        details: str = "",
    ) -> None:
        max_records = int(self.settings.get("max_history_records", 500))
        self.db.insert_history(
            action_type=action_type,
            process_name=process_name,
            pid=pid,
            exe_path=exe_path,
            result=result,
            details=details,
            max_records=max_records,
        )

    def fetch_recent(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        effective_limit = int(limit or self.settings.get("max_history_records", 500))
        return self.db.get_history(limit=effective_limit)

    def clear(self) -> None:
        self.db.clear_history()
