"""Read-only Windows Services inspector."""
from dataclasses import dataclass
import json
import logging
import shutil
import subprocess
import sys
from typing import List, Tuple

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class WindowsServiceInfo:
    service_name: str
    display_name: str
    state: str
    startup_mode: str


class ServicesManager:
    """Queries Windows services using PowerShell CIM/WMI in read-only mode."""

    def list_services(self) -> Tuple[List[WindowsServiceInfo], str]:
        if sys.platform != "win32":
            return [], "Windows Services inspection is available on Windows 11."

        ps_exe = shutil.which("powershell.exe") or shutil.which("pwsh.exe")
        if not ps_exe:
            return [], "PowerShell executable was not found on this system."

        command = (
            "Get-CimInstance -ClassName Win32_Service | "
            "Select-Object Name, DisplayName, State, StartMode | "
            "ConvertTo-Json -Compress"
        )
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

        try:
            completed = subprocess.run(
                [ps_exe, "-NoProfile", "-NonInteractive", "-Command", command],
                capture_output=True,
                text=True,
                timeout=12,
                creationflags=creationflags,
            )
            if completed.returncode != 0:
                err = (completed.stderr or "").strip() or "PowerShell returned a non-zero exit code."
                logger.warning("Service query failed: %s", err)
                return [], err

            raw = (completed.stdout or "").strip()
            if not raw:
                return [], ""

            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                parsed = [parsed]

            services: List[WindowsServiceInfo] = []
            for item in parsed:
                services.append(
                    WindowsServiceInfo(
                        service_name=str(item.get("Name") or ""),
                        display_name=str(item.get("DisplayName") or item.get("Name") or ""),
                        state=str(item.get("State") or "Unknown"),
                        startup_mode=str(item.get("StartMode") or "Unknown"),
                    )
                )
            services.sort(key=lambda s: s.display_name.lower())
            return services, ""

        except subprocess.TimeoutExpired:
            return [], "Timed out while querying Windows services."
        except Exception as exc:
            logger.exception("Unexpected error inspecting Windows services")
            return [], f"Unable to inspect services: {exc}"
