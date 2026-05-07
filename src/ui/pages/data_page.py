"""Data page — preview the input CSV and show descriptive statistics."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.core.path import AppPaths
from src.data.loader import load_consumption_csv
from src.ui.theme import (
    THEME,
    metric_card,
    muted_label,
    panel_style,
    primary_button,
    section_label,
    title_label,
)


_PREVIEW_ROWS = 200


class _LoaderThread(QThread):
    finished_ok = Signal(object)
    failed = Signal(str)

    def __init__(self, csv_path: str) -> None:
        super().__init__()
        self.csv_path = csv_path

    def run(self) -> None:
        try:
            df = load_consumption_csv(self.csv_path)
            self.finished_ok.emit(df)
        except Exception as exc:
            self.failed.emit(str(exc))


class DataPage(QWidget):
    def __init__(self, paths: Optional[AppPaths] = None) -> None:
        super().__init__()
        self.paths = paths or AppPaths.make()
        self.csv_path: Optional[str] = None
        self._df: Optional[pd.DataFrame] = None
        self._worker: Optional[_LoaderThread] = None

        self._build_ui()

        default_csv = self.paths.processed_data_dir / "entsoe_timeseries_2025_hourly.csv"
        if default_csv.exists():
            self.csv_path = str(default_csv)
            self.lbl_source.setText(f"Источник: {default_csv.name}")
            self._load_async()

    def _build_ui(self) -> None:
        self.setStyleSheet(f"background:{THEME['bg']};")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 18, 18, 18)
        outer.setSpacing(14)

        header = QHBoxLayout()
        header.addWidget(title_label("Данные"))
        header.addStretch(1)
        self.btn_open = primary_button("📂 Открыть CSV")
        self.btn_open.clicked.connect(self._open_csv)
        header.addWidget(self.btn_open)
        outer.addLayout(header)

        self.lbl_source = muted_label("Источник: —")
        outer.addWidget(self.lbl_source)

        self.kpi_layout = QHBoxLayout()
        self.kpi_layout.setSpacing(12)
        outer.addLayout(self.kpi_layout)
        self._render_kpis(None)

        self.stats_frame = self._make_stats_frame()
        outer.addWidget(self.stats_frame)

        self.table_frame = self._make_table_frame()
        outer.addWidget(self.table_frame, stretch=1)

    def _make_stats_frame(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(panel_style())
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 16, 20, 16)

        layout.addWidget(section_label("Описательная статистика"))
        self.stats_table = QTableWidget(0, 2)
        self.stats_table.setHorizontalHeaderLabels(["Показатель", "Значение"])
        self.stats_table.horizontalHeader().setStretchLastSection(True)
        self.stats_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.stats_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.stats_table.setSelectionMode(QTableWidget.NoSelection)
        self.stats_table.setStyleSheet(_table_style())
        layout.addWidget(self.stats_table)
        return frame

    def _make_table_frame(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(panel_style())
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 16, 20, 16)

        layout.addWidget(section_label(f"Превью данных (первые {_PREVIEW_ROWS} строк)"))
        self.preview_table = QTableWidget(0, 2)
        self.preview_table.setHorizontalHeaderLabels(["Datetime", "consumption_MW"])
        self.preview_table.horizontalHeader().setStretchLastSection(True)
        self.preview_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.preview_table.setStyleSheet(_table_style())
        layout.addWidget(self.preview_table)
        return frame

    def _open_csv(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Выберите CSV", "", "CSV files (*.csv)")
        if not path:
            return
        self.csv_path = path
        self.lbl_source.setText(f"Источник: {Path(path).name}")
        self._load_async()

    def _load_async(self) -> None:
        if not self.csv_path:
            return
        self.btn_open.setEnabled(False)
        self._worker = _LoaderThread(self.csv_path)
        self._worker.finished_ok.connect(self._on_loaded)
        self._worker.failed.connect(self._on_failed)
        self._worker.start()

    def _on_loaded(self, df: pd.DataFrame) -> None:
        self.btn_open.setEnabled(True)
        self._df = df
        self._render_kpis(df)
        self._render_stats(df)
        self._render_preview(df)

    def _on_failed(self, message: str) -> None:
        self.btn_open.setEnabled(True)
        QMessageBox.critical(self, "Ошибка загрузки", message)

    def _render_kpis(self, df: Optional[pd.DataFrame]) -> None:
        while self.kpi_layout.count():
            item = self.kpi_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        if df is None or df.empty:
            self.kpi_layout.addWidget(metric_card("Записи", "—"))
            self.kpi_layout.addWidget(metric_card("Период", "—"))
            self.kpi_layout.addWidget(metric_card("Среднее", "—"))
            self.kpi_layout.addWidget(metric_card("Размах", "—"))
            return

        s = df["consumption_MW"]
        self.kpi_layout.addWidget(
            metric_card("Записи", f"{len(df):,}".replace(",", " "), accent=THEME["accent"])
        )
        self.kpi_layout.addWidget(
            metric_card(
                "Период",
                f"{df.index.min():%d.%m.%Y} – {df.index.max():%d.%m.%Y}",
            )
        )
        self.kpi_layout.addWidget(
            metric_card(
                "Среднее", f"{s.mean():,.0f} МВт".replace(",", " "), accent=THEME["good"]
            )
        )
        self.kpi_layout.addWidget(
            metric_card(
                "Размах",
                f"{s.min():,.0f} — {s.max():,.0f} МВт".replace(",", " "),
                accent=THEME["warn"],
            )
        )

    def _render_stats(self, df: pd.DataFrame) -> None:
        s = df["consumption_MW"]
        gaps = int(s.isna().sum())
        rows = [
            ("Кол-во наблюдений", f"{len(s):,}".replace(",", " ")),
            ("Период", f"{df.index.min():%Y-%m-%d %H:%M} — {df.index.max():%Y-%m-%d %H:%M}"),
            ("Минимум, МВт", f"{s.min():,.2f}".replace(",", " ")),
            ("Максимум, МВт", f"{s.max():,.2f}".replace(",", " ")),
            ("Среднее, МВт", f"{s.mean():,.2f}".replace(",", " ")),
            ("Медиана, МВт", f"{s.median():,.2f}".replace(",", " ")),
            ("Стд. отклонение, МВт", f"{s.std():,.2f}".replace(",", " ")),
            ("25-й перцентиль", f"{s.quantile(0.25):,.2f}".replace(",", " ")),
            ("75-й перцентиль", f"{s.quantile(0.75):,.2f}".replace(",", " ")),
            ("Пропусков", str(gaps)),
        ]
        self.stats_table.setRowCount(len(rows))
        for i, (k, v) in enumerate(rows):
            self.stats_table.setItem(i, 0, QTableWidgetItem(k))
            self.stats_table.setItem(i, 1, QTableWidgetItem(v))

    def _render_preview(self, df: pd.DataFrame) -> None:
        head = df.head(_PREVIEW_ROWS)
        self.preview_table.setRowCount(len(head))
        for i, (ts, val) in enumerate(zip(head.index, head["consumption_MW"].to_numpy())):
            self.preview_table.setItem(i, 0, QTableWidgetItem(ts.strftime("%Y-%m-%d %H:%M")))
            item = QTableWidgetItem(f"{float(val):,.2f}".replace(",", " "))
            item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.preview_table.setItem(i, 1, item)


def _table_style() -> str:
    return (
        f"QTableWidget {{ background:{THEME['card2']}; color:{THEME['text']}; "
        f"border:none; gridline-color:{THEME['stroke']}; }}"
        f"QHeaderView::section {{ background:{THEME['panel']}; color:{THEME['muted']}; "
        f"border:none; padding:6px; font-weight:700; }}"
    )
