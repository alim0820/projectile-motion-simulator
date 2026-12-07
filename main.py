"""Entry point for the Projectile Motion Simulator desktop application."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# Ensure PySide6 is locked in as the Qt backend before importing pyqtgraph (crucial for Nuitka)
os.environ.setdefault("PYQTGRAPH_QT_LIB", "PySide6")

from PySide6.QtCore import QTimer
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QApplication
# Explicit imports so Nuitka statically bundles optional OpenGL modules used by pyqtgraph
import PySide6.QtOpenGL  # noqa: F401
import PySide6.QtOpenGLWidgets  # noqa: F401
import pyqtgraph as pg

from src.main_window import MainWindow
from src.physics import SimulationConfig, SolverMethod, TerminationStatus, run_simulation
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


def _run_self_check() -> int:
    """Headless startup and physics verification for packaged executable smoke tests."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    icon_file = resource_path("assets/icon.png")
    if not icon_file.exists():
        print(f"SELF-CHECK FAILED: missing icon asset at {icon_file}", file=sys.stderr)
        return 1

    cfg = SimulationConfig(speed=50.0, angle_deg=45.0, air_resistance=True, solver=SolverMethod.RK45)
    result = run_simulation(cfg)
    if result.status != TerminationStatus.IMPACT or abs(result.energy_balance_residual) > 1e-2:
        print("SELF-CHECK FAILED: physics solver verification failed", file=sys.stderr)
        return 1

    pg.setConfigOptions(antialias=True)
    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setWindowIcon(QIcon(str(icon_file)))

    window = MainWindow()
    window.show()

    def _finish() -> None:
        window.close()
        app.quit()

    QTimer.singleShot(350, _finish)
    app.exec()
    print(f"SELF-CHECK OK: {APP_NAME} v{APP_VERSION} (range={result.range_x:.2f} m)")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=f"{APP_NAME} v{APP_VERSION}")
    parser.add_argument("--version", action="store_true", help="Print version and exit.")
    parser.add_argument("--self-check", action="store_true", help="Run headless verification and exit.")
    args, qt_args = parser.parse_known_args()

    if args.version:
        print(f"{APP_NAME} v{APP_VERSION}")
        return
    if args.self_check:
        raise SystemExit(_run_self_check())

    _set_windows_app_id()
    pg.setConfigOptions(antialias=True)

    app = QApplication([sys.argv[0], *qt_args])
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
