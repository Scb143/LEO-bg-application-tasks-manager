"""Conservative Windows process protection rules.

Classification is implemented as a conservative heuristic (not a malware detector):
when uncertain, the process is marked protected.
"""
from dataclasses import dataclass
import ntpath
import os
from pathlib import Path
from typing import FrozenSet, Optional, Sequence, Set

import psutil


@dataclass(frozen=True)
class SafetyVerdict:
    is_protected: bool
    classification: str
    reason: str


SELF_EXECUTABLE_NAMES: FrozenSet[str] = frozenset({
    "leo_windows_cleaner.exe",
    "leowindowscleaner.exe",
})

CRITICAL_WINDOWS_EXECUTABLES: FrozenSet[str] = frozenset({
    "system",
    "system idle process",
    "registry",
    "smss.exe",
    "csrss.exe",
    "wininit.exe",
    "winlogon.exe",
    "services.exe",
    "lsass.exe",
    "lsaiso.exe",
    "svchost.exe",
    "dwm.exe",
    "explorer.exe",
    "sihost.exe",
    "taskhostw.exe",
    "ctfmon.exe",
    "fontdrvhost.exe",
    "conhost.exe",
    "dllhost.exe",
    "rundll32.exe",
    "spoolsv.exe",
    "searchindexer.exe",
    "searchhost.exe",
    "startmenuexperiencehost.exe",
    "shellexperiencehost.exe",
    "runtimebroker.exe",
    "applicationframehost.exe",
    "textinputhost.exe",
    "lockapp.exe",
    "logonui.exe",
    "audiodg.exe",
    "wlanext.exe",
    "dashost.exe",
    "wudfhost.exe",
    "msiexec.exe",
    "trustedinstaller.exe",
    "tiworker.exe",
    "vssvc.exe",
    "msdtc.exe",
    "sppsvc.exe",
    "wmiprvse.exe",
    "ntoskrnl.exe",
    "memory compression",
    "secure system",
})

SECURITY_EXECUTABLES: FrozenSet[str] = frozenset({
    "msmpeng.exe",
    "nissrv.exe",
    "mpdefendercoreservice.exe",
    "securityhealthservice.exe",
    "securityhealthsystray.exe",
    "smartscreen.exe",
    "sensecncproxy.exe",
    "mssense.exe",
    "mbam.exe",
    "mbamservice.exe",
    "mbamtray.exe",
    "avp.exe",
    "avpui.exe",
    "bdagent.exe",
    "vsserv.exe",
    "epsecurityservice.exe",
    "ekrn.exe",
    "egui.exe",
    "avgui.exe",
    "avgsvc.exe",
    "avastui.exe",
    "avastsvc.exe",
    "mcshield.exe",
    "mfevtps.exe",
    "sophosui.exe",
    "sophoshealth.exe",
    "csfalconservice.exe",
    "csfalconcontainer.exe",
    "sentinelagent.exe",
    "sentinelctl.exe",
    "cyserver.exe",
    "taniumclient.exe",
})

SECURITY_PATH_KEYWORDS: FrozenSet[str] = frozenset({
    "windows defender",
    "microsoft defender",
    "malwarebytes",
    "kaspersky",
    "bitdefender",
    "crowdstrike",
    "sentinelone",
    "sophos",
    "mcafee",
    "symantec",
    "norton",
    "eset",
    "avast",
    "avg",
    "trend micro",
    "carbon black",
    "cylance",
    "palo alto",
})

SYSTEM_USER_ACCOUNTS: FrozenSet[str] = frozenset({
    "nt authority\\system",
    "nt authority\\local service",
    "nt authority\\network service",
    "system",
    "local service",
    "network service",
})


def normalize_win_path(raw_path: str) -> str:
    if not raw_path:
        return ""
    cleaned = raw_path.strip().strip('"').strip()
    if not cleaned:
        return ""
    if (len(cleaned) >= 2 and cleaned[1] == ":") or cleaned.startswith("\\"):
        return ntpath.normcase(ntpath.normpath(cleaned))
    return os.path.normcase(os.path.normpath(cleaned))


class ProcessSafetyGuard:
    """Evaluates whether a process must be protected from termination."""

    def __init__(self) -> None:
        self._own_pid: int = os.getpid()
        self._own_ppid: int = os.getppid()
        self._app_root_dir: str = normalize_win_path(str(Path(__file__).resolve().parent.parent))
        self._main_script_path: str = normalize_win_path(
            str(Path(__file__).resolve().parent.parent / "main.py")
        )
        win_dir = os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows"
        self._windows_dir: str = normalize_win_path(win_dir)
        self._protected_self_pids: Set[int] = self._discover_self_tree_pids()

    def _discover_self_tree_pids(self) -> Set[int]:
        """Collects LEO Windows Cleaner's PID, parent launcher (e.g. run.bat cmd.exe / venv wrapper), and children."""
        pids: Set[int] = {self._own_pid}
        if self._own_ppid and self._own_ppid > 4:
            pids.add(self._own_ppid)
        try:
            me = psutil.Process(self._own_pid)
            for parent in me.parents():
                p_name = (parent.name() or "").lower()
                # Protect immediate launcher wrappers (cmd.exe from run.bat, python.exe venv stub)
                if p_name in ("cmd.exe", "python.exe", "pythonw.exe", "conhost.exe", "windowsterminal.exe"):
                    pids.add(parent.pid)
                else:
                    break
            for child in me.children(recursive=True):
                pids.add(child.pid)
        except Exception:
            pass
        return pids

    def is_self_process(
        self,
        pid: int,
        name: str = "",
        exe_path: str = "",
        cmdline: Optional[Sequence[str]] = None,
    ) -> bool:
        if pid in self._protected_self_pids or pid == self._own_pid:
            return True

        norm_name = (name or "").strip().lower()
        if norm_name in SELF_EXECUTABLE_NAMES:
            return True

        norm_path = normalize_win_path(exe_path)
        if norm_path and self._app_root_dir and (
            norm_path == self._app_root_dir or norm_path.startswith(self._app_root_dir + "\\")
        ):
            return True

        if cmdline:
            parts = [str(part).lower().replace("/", "\\") for part in cmdline]
            joined_cmd = " ".join(parts)
            if self._main_script_path and self._main_script_path in joined_cmd:
                return True
            if "leo_windows_cleaner" in joined_cmd or "leowindowscleaner" in joined_cmd:
                return True
            if any(p.endswith("\\main.py") and "leo" in p for p in parts):
                return True

        return False

    def evaluate(
        self,
        pid: int,
        name: str,
        exe_path: str,
        username: str = "",
        cmdline: Optional[Sequence[str]] = None,
    ) -> SafetyVerdict:
        # 1. Kernel / Idle PIDs
        if pid in (0, 4):
            return SafetyVerdict(
                is_protected=True,
                classification="Protected System",
                reason="Critical Windows kernel/system PID (0 or 4).",
            )

        # 2. Protect LEO Windows Cleaner & its launcher/worker processes until Exit button is clicked
        if self.is_self_process(pid=pid, name=name, exe_path=exe_path, cmdline=cmdline):
            return SafetyVerdict(
                is_protected=True,
                classification="Protected Self",
                reason="LEO Windows Cleaner task — protected until you click 'Exit LEO Cleaner'.",
            )

        norm_name = (name or "").strip().lower()
        norm_path = normalize_win_path(exe_path)
        norm_user = (username or "").strip().lower()

        if norm_name in CRITICAL_WINDOWS_EXECUTABLES:
            return SafetyVerdict(
                is_protected=True,
                classification="Protected System",
                reason=f"Critical Windows OS executable ({name}).",
            )

        if norm_name in SECURITY_EXECUTABLES:
            return SafetyVerdict(
                is_protected=True,
                classification="Protected Security",
                reason=f"Windows Defender or endpoint security process ({name}).",
            )

        if not norm_path:
            return SafetyVerdict(
                is_protected=True,
                classification="Protected Unknown",
                reason="Executable path is inaccessible or unknown; protected conservatively.",
            )

        if self._windows_dir and (
            norm_path == self._windows_dir
            or norm_path.startswith(self._windows_dir + "\\")
            or norm_path.startswith("c:\\windows\\")
        ):
            return SafetyVerdict(
                is_protected=True,
                classification="Protected System",
                reason="Executable resides inside the Windows system directory.",
            )

        for keyword in SECURITY_PATH_KEYWORDS:
            if keyword in norm_path:
                return SafetyVerdict(
                    is_protected=True,
                    classification="Protected Security",
                    reason=f"Executable path matches security software directory ({keyword}).",
                )

        if norm_user in SYSTEM_USER_ACCOUNTS:
            return SafetyVerdict(
                is_protected=True,
                classification="Protected System",
                reason=f"Running under built-in Windows service account ({username}).",
            )

        if Path(norm_path).suffix.lower() != ".exe":
            return SafetyVerdict(
                is_protected=True,
                classification="Protected Unknown",
                reason="Non-standard executable extension; protected conservatively.",
            )

        return SafetyVerdict(
            is_protected=False,
            classification="Third-Party App",
            reason="Conservative heuristic: user-space third-party .exe outside Windows/security paths.",
        )
