"""Read-only Windows Startup Manager inspector."""
from dataclasses import dataclass
import logging
import sys
from typing import List

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class StartupEntry:
    name: str
    command: str
    registry_location: str
    scope: str


class StartupManager:
    """Inspects standard Windows Registry Run/RunOnce startup locations in read-only mode."""

    def list_startup_entries(self) -> List[StartupEntry]:
        if sys.platform != "win32":
            return []

        import winreg

        locations = [
            (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", "Current User", "HKCU\...\Run"),
            (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\RunOnce", "Current User", "HKCU\...\RunOnce"),
            (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run", "All Users (System)", "HKLM\...\Run"),
            (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\RunOnce", "All Users (System)", "HKLM\...\RunOnce"),
            (winreg.HKEY_LOCAL_MACHINE, r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run", "All Users (32-bit)", "HKLM\...\WOW6432Node\Run"),
        ]

        entries: List[StartupEntry] = []
        for hive, subkey, scope, label in locations:
            try:
                with winreg.OpenKey(hive, subkey, 0, winreg.KEY_READ) as key:
                    index = 0
                    while True:
                        try:
                            val_name, val_data, _ = winreg.EnumValue(key, index)
                            entries.append(
                                StartupEntry(
                                    name=str(val_name),
                                    command=str(val_data),
                                    registry_location=label,
                                    scope=scope,
                                )
                            )
                            index += 1
                        except OSError:
                            break
            except FileNotFoundError:
                continue
            except PermissionError:
                logger.debug("Permission denied reading registry key %s", label)
                continue
            except Exception as exc:
                logger.warning("Error reading startup registry %s: %s", label, exc)
                continue

        entries.sort(key=lambda e: (e.scope, e.name.lower()))
        return entries
