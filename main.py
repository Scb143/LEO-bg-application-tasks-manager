"""Entry point for LEO Windows Cleaner."""
import logging
import os
import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from leo_cleaner.database import DatabaseManager
from leo_cleaner.history_manager import HistoryManager
from leo_cleaner.settings_manager import SettingsManager
from ui.main_window import MainWindow


def get_bundle_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


def get_app_data_dir() -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        base = Path(local_app_data) / "LEOWindowsCleaner"
    else:
        base = Path.home() / ".leo_windows_cleaner"
    base.mkdir(parents=True, exist_ok=True)
    return base


def configure_logging(data_dir: Path) -> None:
    log_file = data_dir / "leo_cleaner.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def ensure_icon(bundle_dir: Path, data_dir: Path) -> Path:
    bundled_icon = bundle_dir / "assets" / "leo_icon.ico"
    if bundled_icon.exists():
        return bundled_icon
    generated_icon = data_dir / "leo_icon.ico"
    if not generated_icon.exists():
        try:
            from assets.generate_icon import generate_ico
            generate_ico(generated_icon)
        except Exception:
            pass
    return generated_icon


def main() -> int:
    bundle_dir = get_bundle_dir()
    data_dir = get_app_data_dir()
    configure_logging(data_dir)
    logger = logging.getLogger("leo_cleaner.main")
    logger.info("Launching LEO Windows Cleaner...")

    app = QApplication(sys.argv)
    app.setApplicationName("LEO Windows Cleaner")
    app.setOrganizationName("LEOWindowsCleaner")
    app.setQuitOnLastWindowClosed(False)

    icon_path = ensure_icon(bundle_dir, data_dir)
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    try:
        default_cfg = bundle_dir / "config" / "default_settings.json"
        settings_manager = SettingsManager(
            settings_path=data_dir / "settings.json",
            default_settings_path=default_cfg,
        )
        db_manager = DatabaseManager(db_path=data_dir / "leo_cleaner.db")
        history_manager = HistoryManager(db_manager=db_manager, settings_manager=settings_manager)
    except Exception as exc:
        logger.exception("Critical initialization failure")
        QMessageBox.critical(
            None,
            "LEO Windows Cleaner - Startup Error",
            f"Failed to initialize storage or configuration:\n{exc}",
        )
        return 1

    window = MainWindow(
        settings_manager=settings_manager,
        db_manager=db_manager,
        history_manager=history_manager,
        icon_path=icon_path if icon_path.exists() else None,
    )

    if bool(settings_manager.get("start_minimized", False)) and window.tray_icon:
        window.hide()
    else:
        window.show()

    exit_code = app.exec()
    db_manager.close()
    logger.info("LEO Windows Cleaner exited cleanly with code %s.", exit_code)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
