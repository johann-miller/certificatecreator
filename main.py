"""Entry point for the Variable Data Print tool."""
from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication

from core import font_manager
from ui.main_window import MainWindow


PROJECT_ROOT = Path(__file__).resolve().parent


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("VDP Tool")
    # Register bundled fonts before any widget reads QFontDatabase.
    font_manager.register_directory(PROJECT_ROOT / "assets" / "fonts")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
