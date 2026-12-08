import tempfile
import unittest
from pathlib import Path

from leo_cleaner.database import DatabaseManager


class TestDatabaseManager(unittest.TestCase):
    def test_approval_revocation_and_history(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = DatabaseManager(Path(tmp) / "test.db")
            exe = r"C:\Tools\SampleApp.exe"

            self.assertFalse(db.is_approved(exe))
            self.assertTrue(db.approve_application(exe, "SampleApp.exe", "unit test"))
            self.assertTrue(db.is_approved(r"c:\tools\sampleapp.exe"))

            apps = db.list_approved_applications()
            self.assertEqual(len(apps), 1)
            self.assertEqual(apps[0]["app_name"], "SampleApp.exe")

            self.assertTrue(db.revoke_application(exe))
            self.assertFalse(db.is_approved(exe))

            for i in range(10):
                db.insert_history(
                    action_type="Test",
                    process_name="SampleApp.exe",
                    pid=1000 + i,
                    exe_path=exe,
                    result="OK",
                    max_records=5,
                )
            history = db.get_history(limit=20)
            self.assertEqual(len(history), 5)
            db.close()


if __name__ == "__main__":
    unittest.main()
