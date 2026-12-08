@echo off
setlocal
cd /d "%~dp0"

echo ==================================================
echo   LEO Windows Cleaner - PyInstaller Build
echo ==================================================

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [INFO] Creating virtual environment...
    python -m venv .venv
)

echo [INFO] Installing dependencies and PyInstaller...
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>&1
".venv\Scripts\python.exe" -m pip install -r requirements.txt

if not exist "assets\leo_icon.ico" (
    ".venv\Scripts\python.exe" assets\generate_icon.py
)

echo [INFO] Building standalone Windows executable...
".venv\Scripts\pyinstaller.exe" ^
    --noconfirm ^
    --clean ^
    --windowed ^
    --onefile ^
    --name "LEO_Windows_Cleaner" ^
    --icon "assets\leo_icon.ico" ^
    --add-data "config\default_settings.json;config" ^
    --add-data "assets;assets" ^
    main.py

if errorlevel 1 (
    echo [ERROR] Build failed.
    pause
    exit /b 1
)

echo [SUCCESS] Executable built at: dist\LEO_Windows_Cleaner.exe
pause
endlocal
