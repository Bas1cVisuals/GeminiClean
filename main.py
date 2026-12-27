"""GeminiClean — Desktop launcher."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from geminiclean import APP_NAME
from geminiclean.icons import make_app_icon, save_icon_assets
from geminiclean.main_window import MainWindow
from geminiclean.theme import QSS


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    app.setStyleSheet(QSS)

    icon = make_app_icon()
    app.setWindowIcon(icon)

    if not getattr(sys, "frozen", False):
        assets_dir = Path(__file__).resolve().parent / "assets"
        if not (assets_dir / "icon.ico").exists():
            save_icon_assets(assets_dir)

    win = MainWindow()
    win.setWindowIcon(icon)
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
