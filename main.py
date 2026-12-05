"""Entry point for the Projectile Motion Simulator desktop application."""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Ensure PySide6 is locked in as the Qt backend before importing pyqtgraph (crucial for Nuitka)
os.environ.setdefault("PYQTGRAPH_QT_LIB", "PySide6")

from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QApplication
import pyqtgraph as pg

from src.main_window import MainWindow
from src.version import APP_AUTHOR, APP_NAME, APP_VERSION


def resource_path(relative_path: str) -> Path:
    """Resolve resource paths reliably both from source and inside Nuitka onefile bundles."""
    base_dir = Path(__file__).resolve().parent
    return base_dir / relative_path


def _set_windows_app_id() -> None:
    """Set Windows AppUserModelID so the taskbar groups and displays the app icon properly."""
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                f"{APP_AUTHOR}.ProjectileMotionStudio.{APP_VERSION}"
            )
        except Exception:
            pass


def main() -> None:
    _set_windows_app_id()
    pg.setConfigOptions(antialias=True)

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_AUTHOR)
    app.setApplicationVersion(APP_VERSION)
    app.setFont(QFont("Inter", 10))

    icon_file = resource_path("assets/icon.png")
    if icon_file.exists():
        app.setWindowIcon(QIcon(str(icon_file)))

    window = MainWindow()
    if icon_file.exists():
        window.setWindowIcon(QIcon(str(icon_file)))
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
