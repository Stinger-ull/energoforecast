"""Programmatic screen capture of all 7 GUI pages.

Runs the Qt application in offscreen mode (no X server required), loads
the bundled CSV, switches between pages and saves PNG snapshots.

Usage::

    QT_QPA_PLATFORM=offscreen python docs/diploma/screenshots/capture_screens.py
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")

# make repo root importable
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication  # noqa: E402
from PySide6.QtCore import QTimer  # noqa: E402

from src.ui.main_window import MainWindow  # noqa: E402


OUT_DIR = ROOT / "docs" / "diploma" / "screenshots"
OUT_DIR.mkdir(parents=True, exist_ok=True)


PAGES = [
    (0, "page_1_overview.png",      "Обзор"),
    (1, "page_2_forecast.png",      "Прогноз"),
    (2, "page_3_analytics.png",     "Аналитика"),
    (3, "page_4_data.png",          "Данные"),
    (4, "page_5_model.png",         "Модель"),
    (5, "page_6_reports.png",       "Отчёты"),
    (6, "page_7_architecture.png",  "Архитектура"),
]


def main() -> int:
    app = QApplication(sys.argv)
    win = MainWindow()
    win.resize(1360, 860)
    win.show()
    QApplication.processEvents()

    # Try to load the bundled CSV via the forecast page if it has the
    # standard slot. We only call methods that the page exposes; if not
    # available, the page is captured in its empty state which is fine.
    csv_path = ROOT / "data" / "processed" / "entsoe_timeseries_2025_hourly.csv"
    fp = win.page_forecast
    for cand in ("load_csv", "open_csv", "_load_csv", "load_data"):
        m = getattr(fp, cand, None)
        if callable(m):
            try:
                m(str(csv_path))
                break
            except Exception:
                pass
    QApplication.processEvents()

    # Allow charts a brief moment to render
    deadline = time.time() + 1.5
    while time.time() < deadline:
        QApplication.processEvents()

    for idx, fname, _ in PAGES:
        win.stack.setCurrentIndex(idx)
        QApplication.processEvents()
        # Give matplotlib widgets a tick to repaint
        for _ in range(5):
            QApplication.processEvents()
            time.sleep(0.05)
        pixmap = win.grab()
        out = OUT_DIR / fname
        ok = pixmap.save(str(out), "PNG")
        print(f"  [{'OK' if ok else 'FAIL'}] {fname}  ({pixmap.width()}x{pixmap.height()})")

    QTimer.singleShot(0, app.quit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
