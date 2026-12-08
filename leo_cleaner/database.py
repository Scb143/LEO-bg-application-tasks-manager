"""SQLite persistence for approved applications and bounded activity history."""
from datetime import datetime, timezone
import logging
from pathlib import Path
import sqlite3
import threading
from typing import Any, Dict, List, Optional, Set

from leo_cleaner.safety import normalize_win_path

logger = logging.getLogger(__name__)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class DatabaseManager:
    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._initialize_schema()

    def _initialize_schema(self) -> None:
        with self._lock:
            cur = self._conn.cursor()
            cur.execute("PRAGMA journal_mode=WAL;")
            cur.execute("PRAGMA synchronous=NORMAL;")
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS approved_applications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    normalized_path TEXT NOT NULL UNIQUE,
                    exe_path TEXT NOT NULL,
                    app_name TEXT NOT NULL,
                    approved_at TEXT NOT NULL,
                    notes TEXT DEFAULT ''
                );
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS activity_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    process_name TEXT NOT NULL,
                    pid INTEGER,
                    exe_path TEXT DEFAULT '',
                    result TEXT NOT NULL,
                    details TEXT DEFAULT ''
                );
                """
            )
            self._conn.commit()

    def approve_application(self, exe_path: str, app_name: str, notes: str = "") -> bool:
        norm = normalize_win_path(exe_path)
        if not norm:
            return False
        with self._lock:
            try:
                self._conn.execute(
                    """
                    INSERT INTO approved_applications (normalized_path, exe_path, app_name, approved_at, notes)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(normalized_path) DO UPDATE SET
                        exe_path = excluded.exe_path,
                        app_name = excluded.app_name,
                        approved_at = excluded.approved_at,
                        notes = excluded.notes;
                    """,
                    (norm, exe_path.strip(), app_name.strip(), utc_now_iso(), notes.strip()),
                )
                self._conn.commit()
                return True
            except sqlite3.Error as exc:
                logger.error("Failed to approve application %s: %s", exe_path, exc)
                return False

    def revoke_application(self, exe_path: str) -> bool:
        norm = normalize_win_path(exe_path)
        if not norm:
            return False
        with self._lock:
            try:
                cur = self._conn.execute(
                    "DELETE FROM approved_applications WHERE normalized_path = ?;",
                    (norm,),
                )
                self._conn.commit()
                return cur.rowcount > 0
            except sqlite3.Error as exc:
                logger.error("Failed to revoke application %s: %s", exe_path, exc)
                return False

    def is_approved(self, exe_path: str) -> bool:
        norm = normalize_win_path(exe_path)
        if not norm:
            return False
        with self._lock:
            cur = self._conn.execute(
                "SELECT 1 FROM approved_applications WHERE normalized_path = ? LIMIT 1;",
                (norm,),
            )
            return cur.fetchone() is not None

    def get_approved_paths_set(self) -> Set[str]:
        with self._lock:
            cur = self._conn.execute("SELECT normalized_path FROM approved_applications;")
            return {row["normalized_path"] for row in cur.fetchall()}

    def list_approved_applications(self) -> List[Dict[str, Any]]:
        with self._lock:
            cur = self._conn.execute(
                """
                SELECT id, normalized_path, exe_path, app_name, approved_at, notes
                FROM approved_applications
                ORDER BY app_name COLLATE NOCASE ASC;
                """
            )
            return [dict(row) for row in cur.fetchall()]

    def insert_history(
        self,
        action_type: str,
        process_name: str,
        pid: Optional[int],
        exe_path: str,
        result: str,
        details: str = "",
        max_records: int = 500,
    ) -> None:
        with self._lock:
            try:
                self._conn.execute(
                    """
                    INSERT INTO activity_history (timestamp, action_type, process_name, pid, exe_path, result, details)
                    VALUES (?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        utc_now_iso(),
                        action_type,
                        process_name,
                        pid,
                        exe_path or "",
                        result,
                        details or "",
                    ),
                )
                limit = max(1, int(max_records))
                cur = self._conn.execute(
                    "SELECT id FROM activity_history ORDER BY id DESC LIMIT 1 OFFSET ?;",
                    (limit,),
                )
                cutoff = cur.fetchone()
                if cutoff is not None:
                    self._conn.execute(
                        "DELETE FROM activity_history WHERE id <= ?;",
                        (cutoff["id"],),
                    )
                self._conn.commit()
            except sqlite3.Error as exc:
                logger.error("Failed to record history entry: %s", exc)

    def get_history(self, limit: int = 500) -> List[Dict[str, Any]]:
        with self._lock:
            cur = self._conn.execute(
                """
                SELECT id, timestamp, action_type, process_name, pid, exe_path, result, details
                FROM activity_history
                ORDER BY id DESC
                LIMIT ?;
                """,
                (max(1, int(limit)),),
            )
            return [dict(row) for row in cur.fetchall()]

    def clear_history(self) -> None:
        with self._lock:
            try:
                self._conn.execute("DELETE FROM activity_history;")
                self._conn.commit()
            except sqlite3.Error as exc:
                logger.error("Failed to clear history: %s", exc)

    def close(self) -> None:
        with self._lock:
            try:
                self._conn.close()
            except sqlite3.Error:
                pass
