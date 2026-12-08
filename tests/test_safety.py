import os
import unittest

from leo_cleaner.safety import ProcessSafetyGuard


class TestProcessSafetyGuard(unittest.TestCase):
    def setUp(self) -> None:
        self.guard = ProcessSafetyGuard()

    def test_kernel_pids_protected(self) -> None:
        self.assertTrue(self.guard.evaluate(0, "System Idle Process", "").is_protected)
        self.assertTrue(self.guard.evaluate(4, "System", "").is_protected)

    def test_self_pid_and_self_tasks_protected(self) -> None:
        verdict = self.guard.evaluate(os.getpid(), "python.exe", r"C:\Python313\python.exe")
        self.assertTrue(verdict.is_protected)
        self.assertEqual(verdict.classification, "Protected Self")

        # Packaged exe name protection
        v_exe = self.guard.evaluate(8888, "LEO_Windows_Cleaner.exe", r"D:\Tools\LEO_Windows_Cleaner.exe")
        self.assertTrue(v_exe.is_protected)
        self.assertEqual(v_exe.classification, "Protected Self")

        # Python process launching LEO_Windows_Cleaner main.py protection
        v_cmd = self.guard.evaluate(
            8889,
            "python.exe",
            r"C:\Python313\python.exe",
            cmdline=["python.exe", r"C:\Tools\LEO_Windows_Cleaner\main.py"],
        )
        self.assertTrue(v_cmd.is_protected)
        self.assertEqual(v_cmd.classification, "Protected Self")

    def test_windows_directory_protected(self) -> None:
        verdict = self.guard.evaluate(1234, "custom.exe", r"C:\Windows\System32\custom.exe")
        self.assertTrue(verdict.is_protected)

    def test_critical_names_protected(self) -> None:
        for name in ("explorer.exe", "dwm.exe", "svchost.exe", "lsass.exe", "csrss.exe"):
            v = self.guard.evaluate(2222, name, rf"D:\FakeFolder\{name}")
            self.assertTrue(v.is_protected, f"{name} must be protected")

    def test_security_software_protected(self) -> None:
        v = self.guard.evaluate(3333, "MsMpEng.exe", r"C:\ProgramData\Microsoft\Windows Defender\Platform\MsMpEng.exe")
        self.assertTrue(v.is_protected)
        v2 = self.guard.evaluate(3334, "csfalconservice.exe", r"C:\Program Files\CrowdStrike\csfalconservice.exe")
        self.assertTrue(v2.is_protected)

    def test_unknown_empty_path_protected(self) -> None:
        v = self.guard.evaluate(4444, "mystery.exe", "")
        self.assertTrue(v.is_protected)

    def test_third_party_user_app_eligible(self) -> None:
        v = self.guard.evaluate(
            5555,
            "MyCustomApp.exe",
            r"C:\Users\Alice\AppData\Local\Programs\MyCustomApp\MyCustomApp.exe",
            username=r"DESKTOP\Alice",
        )
        self.assertFalse(v.is_protected)
        self.assertEqual(v.classification, "Third-Party App")


if __name__ == "__main__":
    unittest.main()
