"""Analytics page — seasonality profiles and STL decomposition."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from src.core.path import AppPaths
from src.data.loader import load_consumption_csv
from src.ui.theme import (
    THEME,
    muted_label,
    panel_style,
    primary_button,
    section_label,
    title_label,
)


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


def _styled_axes(ax) -> None:
    ax.set_facecolor(THEME["card2"])
    ax.tick_params(colors=THEME["muted"])
    for spine in ax.spines.values():
        spine.set_color(THEME["stroke"])
    ax.grid(True, alpha=0.18)
    ax.title.set_color("white")
    ax.xaxis.label.set_color(THEME["muted"])
    ax.yaxis.label.set_color(THEME["muted"])


class _SeasonalityPlot(FigureCanvas):
    def __init__(self) -> None:
        self.fig = Figure(figsize=(10, 6), dpi=100)
        super().__init__(self.fig)
        self.fig.set_facecolor(THEME["panel"])

    def render(self, df: pd.DataFrame) -> None:
        self.fig.clear()
        s = df["consumption_MW"]

        ax1 = self.fig.add_subplot(2, 2, 1)
        hourly = s.groupby(df.index.hour).mean()
        ax1.plot(hourly.index, hourly.values, color=THEME["accent"], linewidth=2.4, marker="o")
        ax1.set_title("Средняя нагрузка по часам суток")
        ax1.set_xlabel("Час")
        ax1.set_ylabel("МВт")
        _styled_axes(ax1)

        ax2 = self.fig.add_subplot(2, 2, 2)
        dow = s.groupby(df.index.dayofweek).mean()
        labels = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
        ax2.bar(range(7), [dow.get(i, np.nan) for i in range(7)], color=THEME["good"])
        ax2.set_xticks(range(7))
        ax2.set_xticklabels(labels)
        ax2.set_title("Средняя нагрузка по дням недели")
        ax2.set_ylabel("МВт")
        _styled_axes(ax2)

        ax3 = self.fig.add_subplot(2, 2, 3)
        monthly = s.groupby(df.index.month).mean()
        ax3.plot(monthly.index, monthly.values, color=THEME["warn"], linewidth=2.4, marker="s")
        ax3.set_title("Сезонность по месяцам")
        ax3.set_xlabel("Месяц")
        ax3.set_ylabel("МВт")
        ax3.set_xticks(range(1, 13))
        _styled_axes(ax3)

        ax4 = self.fig.add_subplot(2, 2, 4)
        pivot = (
            s.groupby([df.index.dayofweek, df.index.hour])
            .mean()
            .unstack(level=1)
        )
        if pivot.shape == (7, 24):
            im = ax4.imshow(pivot.to_numpy(), aspect="auto", cmap="viridis", origin="upper")
            ax4.set_title("Профиль (день недели × час)")
            ax4.set_xlabel("Час")
            ax4.set_yticks(range(7))
            ax4.set_yticklabels(labels)
            cbar = self.fig.colorbar(im, ax=ax4, fraction=0.04, pad=0.02)
            cbar.ax.tick_params(colors=THEME["muted"])
        _styled_axes(ax4)

        self.fig.tight_layout()
        self.draw()


class _DecompositionPlot(FigureCanvas):
    def __init__(self) -> None:
        self.fig = Figure(figsize=(10, 6), dpi=100)
        super().__init__(self.fig)
        self.fig.set_facecolor(THEME["panel"])

    def render(self, df: pd.DataFrame) -> None:
        self.fig.clear()
        s = df["consumption_MW"]
        # Use a recent slice to keep STL fast and readable.
        slice_ = s.tail(24 * 60)  # ~60 days
        try:
            from statsmodels.tsa.seasonal import STL

            stl = STL(slice_, period=24, robust=True)
            res = stl.fit()
            trend = res.trend
            seasonal = res.seasonal
            resid = res.resid
        except Exception:
            trend = slice_.rolling(24, center=True).mean()
            seasonal = slice_ - trend
            resid = pd.Series(np.zeros(len(slice_)), index=slice_.index)

        for i, (title, series, color) in enumerate(
            [
                ("Наблюдение", slice_, THEME["accent"]),
                ("Тренд", trend, THEME["good"]),
                ("Сезонность (24ч)", seasonal, THEME["warn"]),
                ("Остатки", resid, THEME["bad"]),
            ]
        ):
            ax = self.fig.add_subplot(4, 1, i + 1)
            ax.plot(series.index, series.values, color=color, linewidth=1.6)
            ax.set_title(title)
            _styled_axes(ax)

        self.fig.tight_layout()
        self.draw()


class AnalyticsPage(QWidget):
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
        header.addWidget(title_label("Аналитика"))
        header.addStretch(1)
        self.btn_open = primary_button("📂 Открыть CSV")
        self.btn_open.clicked.connect(self._open_csv)
        header.addWidget(self.btn_open)
        outer.addLayout(header)

        self.lbl_source = muted_label("Источник: —")
        outer.addWidget(self.lbl_source)

        season_frame = QFrame()
        season_frame.setStyleSheet(panel_style())
        season_layout = QVBoxLayout(season_frame)
        season_layout.setContentsMargins(20, 16, 20, 16)
        season_layout.addWidget(section_label("Сезонные профили"))
        self.seasonality = _SeasonalityPlot()
        season_layout.addWidget(self.seasonality)
        outer.addWidget(season_frame, stretch=1)

        decomp_frame = QFrame()
        decomp_frame.setStyleSheet(panel_style())
        decomp_layout = QVBoxLayout(decomp_frame)
        decomp_layout.setContentsMargins(20, 16, 20, 16)
        decomp_layout.addWidget(section_label("STL-разложение (последние ~60 дней, период 24ч)"))
        self.decomp = _DecompositionPlot()
        decomp_layout.addWidget(self.decomp)
        outer.addWidget(decomp_frame, stretch=1)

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
        self.seasonality.render(df)
        self.decomp.render(df)

    def _on_failed(self, message: str) -> None:
        self.btn_open.setEnabled(True)
        QMessageBox.critical(self, "Ошибка загрузки", message)
