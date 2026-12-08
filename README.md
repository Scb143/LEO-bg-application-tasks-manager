# LEO Windows Cleaner (v3 — Self-Process Isolation & Dedicated Exit Control)

A lightweight, responsive Windows 11 64-bit desktop utility built with **Python 3.13**, **PySide6**, **psutil**, and **SQLite** for real-time process monitoring, conservative Windows system protection, manual multi-process termination, and opt-in automatic management of user-approved third-party applications.

## Key Protections & Improvements in v3

- **Complete Self-Process Protection**:
  - Protects LEO Windows Cleaner's current PID, parent/child process tree (such as `run.bat` / `cmd.exe` launcher or Python wrapper), command-line invocations referencing `LEO_Windows_Cleaner` / `main.py`, and executable names (`leo_windows_cleaner.exe`).
  - Both manual termination and the Intelligent Automatic Cleaner reject terminating any LEO Windows Cleaner process unless the user explicitly clicks the dedicated **Exit LEO Cleaner** button.
- **Dedicated "Exit LEO Cleaner" Button**:
  - Added a prominent **Exit LEO Cleaner** button in the sidebar (with a confirmation dialog) as well as the System Tray menu so closing or minimizing the window keeps background monitoring alive until you explicitly exit.
- **Non-Blocking Performance**:
  - Background `QThread` workers for scanning, inspection, and concurrent `psutil.wait_procs()` termination, plus static process metadata caching and incremental table updates.

## Quick Start (Windows 11)

1. Extract `LEO_Windows_Cleaner_v3.zip` to a folder (e.g., `C:\Tools\LEO_Windows_Cleaner`).
2. Double-click **`run.bat`** (no administrator privileges required).
3. To build a standalone `.exe`, double-click **`build_exe.bat`** (outputs `dist\LEO_Windows_Cleaner.exe`).

## Running Tests

```bat
.venv\Scripts\python.exe -m unittest discover -s tests -v
```
"# LEO-bg-application-tasks-manager" 
