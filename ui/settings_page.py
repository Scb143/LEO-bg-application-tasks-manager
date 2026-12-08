"""Application Settings page with persistent storage."""
import sys
from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from leo_cleaner.settings_manager import SettingsManager


class SettingsPage(QWidget):
    settings_saved = Signal()
    theme_changed = Signal(str)

    def __init__(self, settings_manager: SettingsManager, parent=None) -> None:
        super().__init__(parent)
        self.settings = settings_manager

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        title = QLabel("Settings")
        title.setObjectName("SectionTitle")
        root.addWidget(title)

        card = QFrame()
        card.setObjectName("Card")
        grid = QGridLayout(card)
        grid.setContentsMargins(18, 16, 18, 16)
        grid.setSpacing(14)

        grid.addWidget(QLabel("Monitoring Refresh Interval (seconds):"), 0, 0)
        self.refresh_spin = QDoubleSpinBox()
        self.refresh_spin.setRange(0.5, 60.0)
        self.refresh_spin.setSingleStep(0.5)
        self.refresh_spin.setDecimals(1)
        grid.addWidget(self.refresh_spin, 0, 1)

        grid.addWidget(QLabel("Minimized Refresh Interval (seconds):"), 1, 0)
        self.min_refresh_spin = QDoubleSpinBox()
        self.min_refresh_spin.setRange(1.0, 120.0)
        self.min_refresh_spin.setSingleStep(1.0)
        self.min_refresh_spin.setDecimals(1)
        grid.addWidget(self.min_refresh_spin, 1, 1)

        self.pause_min_chk = QCheckBox("Pause background process scanning completely when minimized")
        grid.addWidget(self.pause_min_chk, 2, 0, 1, 2)

        self.tray_chk = QCheckBox("Minimize to Windows System Tray when closing window (keeps monitoring active)")
        grid.addWidget(self.tray_chk, 3, 0, 1, 2)

        self.start_min_chk = QCheckBox("Start minimized to System Tray")
        grid.addWidget(self.start_min_chk, 4, 0, 1, 2)

        self.windows_startup_chk = QCheckBox("Launch LEO Windows Cleaner automatically when signing in to Windows")
        grid.addWidget(self.windows_startup_chk, 5, 0, 1, 2)

        grid.addWidget(QLabel("Application Theme:"), 6, 0)
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Dark Theme", "Light Theme"])
        grid.addWidget(self.theme_combo, 6, 1)

        grid.addWidget(QLabel("Maximum Stored History Records:"), 7, 0)
        self.max_hist_spin = QSpinBox()
        self.max_hist_spin.setRange(50, 10000)
        self.max_hist_spin.setSingleStep(50)
        grid.addWidget(self.max_hist_spin, 7, 1)

        root.addWidget(card)

        btn_row = QHBoxLayout()
        self.reset_btn = QPushButton("Reset to Defaults")
        self.reset_btn.clicked.connect(self._reset_defaults)
        btn_row.addWidget(self.reset_btn)

        btn_row.addStretch()

        self.save_btn = QPushButton("Save Settings")
        self.save_btn.setObjectName("PrimaryButton")
        self.save_btn.clicked.connect(self._save_settings)
        btn_row.addWidget(self.save_btn)
        root.addLayout(btn_row)
        root.addStretch()

        self.load_from_settings()

    def load_from_settings(self) -> None:
        self.refresh_spin.setValue(float(self.settings.get("refresh_interval_sec", 2.5)))
        self.min_refresh_spin.setValue(float(self.settings.get("minimized_refresh_interval_sec", 8.0)))
        self.pause_min_chk.setChecked(bool(self.settings.get("pause_when_minimized", False)))
        self.tray_chk.setChecked(bool(self.settings.get("minimize_to_tray", True)))
        self.start_min_chk.setChecked(bool(self.settings.get("start_minimized", False)))
        self.windows_startup_chk.setChecked(self._is_startup_registered())
        theme = str(self.settings.get("theme", "dark")).lower()
        self.theme_combo.setCurrentIndex(0 if theme == "dark" else 1)
        self.max_hist_spin.setValue(int(self.settings.get("max_history_records", 500)))

    def _save_settings(self) -> None:
        theme = "dark" if self.theme_combo.currentIndex() == 0 else "light"
        self.settings.update({
            "refresh_interval_sec": round(self.refresh_spin.value(), 1),
            "minimized_refresh_interval_sec": round(self.min_refresh_spin.value(), 1),
            "pause_when_minimized": self.pause_min_chk.isChecked(),
            "minimize_to_tray": self.tray_chk.isChecked(),
            "start_minimized": self.start_min_chk.isChecked(),
            "theme": theme,
            "max_history_records": int(self.max_hist_spin.value()),
        })
        self._apply_windows_startup(self.windows_startup_chk.isChecked())
        self.theme_changed.emit(theme)
        self.settings_saved.emit()
        QMessageBox.information(self, "Settings Saved", "Your settings have been saved.")

    def _reset_defaults(self) -> None:
        self.settings.reset_to_defaults()
        self._apply_windows_startup(False)
        self.load_from_settings()
        self.theme_changed.emit(str(self.settings.get("theme", "dark")))
        self.settings_saved.emit()

    @staticmethod
    def _is_startup_registered() -> bool:
        if sys.platform != "win32":
            return False
        try:
            import winreg
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_READ,
            ) as key:
                winreg.QueryValueEx(key, "LEOWindowsCleaner")
                return True
        except Exception:
            return False

    @staticmethod
    def _apply_windows_startup(enable: bool) -> None:
        if sys.platform != "win32":
            return
        try:
            import winreg
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_SET_VALUE,
            ) as key:
                if enable:
                    if getattr(sys, "frozen", False):
                        cmd = f'"{sys.executable}"'
                    else:
                        main_script = Path(__file__).resolve().parent.parent / "main.py"
                        pythonw = Path(sys.executable).with_name("pythonw.exe")
                        py_bin = pythonw if pythonw.exists() else Path(sys.executable)
                        cmd = f'"{py_bin}" "{main_script}"'
                    winreg.SetValueEx(key, "LEOWindowsCleaner", 0, winreg.REG_SZ, cmd)
                else:
                    try:
                        winreg.DeleteValue(key, "LEOWindowsCleaner")
                    except FileNotFoundError:
                        pass
        except Exception:
            pass
