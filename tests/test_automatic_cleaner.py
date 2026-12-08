import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from leo_cleaner.automatic_cleaner import AutomaticCleanerEngine
from leo_cleaner.database import DatabaseManager
from leo_cleaner.process_classifier import ProcessClassifier
from leo_cleaner.process_manager import TerminationResult
from leo_cleaner.process_monitor import ProcessInfo
from leo_cleaner.settings_manager import SettingsManager


class TestAutomaticCleaner(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        base = Path(self.tmp_dir.name)
        self.settings = SettingsManager(base / "settings.json")
        self.db = DatabaseManager(base / "test.db")
        self.classifier = ProcessClassifier()
        self.mock_pm = MagicMock()
        self.mock_pm.terminate_process.return_value = TerminationResult(
            pid=7777,
            name="HeavyApp.exe",
            exe_path=r"C:\Apps\HeavyApp.exe",
            success=True,
            status="Terminated",
            message="Mock terminated",
        )
        self.engine = AutomaticCleanerEngine(
            settings_manager=self.settings,
            db_manager=self.db,
            classifier=self.classifier,
            process_manager=self.mock_pm,
        )

    def tearDown(self) -> None:
        self.db.close()
        self.tmp_dir.cleanup()

    def _make_proc(self, pid=7777, name="HeavyApp.exe", exe=r"C:\Apps\HeavyApp.exe", cpu=92.0, ram=20.0):
        return ProcessInfo(
            pid=pid,
            name=name,
            cpu_percent=cpu,
            ram_percent=ram,
            ram_mb=512.0,
            username=r"PC\User",
            status="running",
            exe_path=exe,
            is_protected=False,
            classification="Third-Party App",
            classification_reason="Test",
            is_approved=True,
        )

    def test_off_by_default_does_nothing(self) -> None:
        proc = self._make_proc()
        self.db.approve_application(proc.exe_path, proc.name)
        results = self.engine.evaluate_and_clean([proc], now=100.0)
        self.assertEqual(results, [])
        self.mock_pm.terminate_process.assert_not_called()

    def test_unapproved_app_never_terminated(self) -> None:
        self.settings.set("auto_clean_enabled", True)
        proc = self._make_proc()
        self.engine.evaluate_and_clean([proc], now=100.0)
        self.engine.evaluate_and_clean([proc], now=150.0)
        self.mock_pm.terminate_process.assert_not_called()

    def test_self_process_never_terminated_even_if_approved(self) -> None:
        self.settings.update({
            "auto_clean_enabled": True,
            "cpu_threshold_percent": 50.0,
            "sustained_duration_sec": 5,
        })
        self_proc = self._make_proc(
            pid=9991,
            name="LEO_Windows_Cleaner.exe",
            exe=r"C:\Tools\LEO_Windows_Cleaner.exe",
            cpu=99.0,
        )
        self.db.approve_application(self_proc.exe_path, self_proc.name)
        self.engine.evaluate_and_clean([self_proc], now=100.0)
        res = self.engine.evaluate_and_clean([self_proc], now=120.0)
        self.assertEqual(res, [])
        self.mock_pm.terminate_process.assert_not_called()

    def test_sustained_duration_and_cooldown(self) -> None:
        self.settings.update({
            "auto_clean_enabled": True,
            "cpu_threshold_percent": 85.0,
            "sustained_duration_sec": 20,
            "cooldown_sec": 300,
        })
        proc = self._make_proc(cpu=90.0)
        self.db.approve_application(proc.exe_path, proc.name)

        self.assertEqual(self.engine.evaluate_and_clean([proc], now=100.0), [])
        self.assertEqual(self.engine.evaluate_and_clean([proc], now=115.0), [])
        self.mock_pm.terminate_process.assert_not_called()

        res = self.engine.evaluate_and_clean([proc], now=121.0)
        self.assertEqual(len(res), 1)
        self.mock_pm.terminate_process.assert_called_once()

        self.assertEqual(self.engine.evaluate_and_clean([proc], now=200.0), [])
        self.assertEqual(self.engine.evaluate_and_clean([proc], now=250.0), [])
        self.mock_pm.terminate_process.assert_called_once()


if __name__ == "__main__":
    unittest.main()
