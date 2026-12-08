@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ==================================================
echo   LEO Windows Cleaner - Launcher
echo ==================================================

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python 3.13 64-bit from https://www.python.org/downloads/
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [INFO] Creating Python virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
)

echo [INFO] Installing/verifying dependencies...
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>&1
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install required packages.
    pause
    exit /b 1
)

if not exist "assets\leo_icon.ico" (
    ".venv\Scripts\python.exe" assets\generate_icon.py
)

echo [INFO] Starting LEO Windows Cleaner...
".venv\Scripts\python.exe" main.py
endlocal
