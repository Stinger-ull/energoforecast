from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.dates as mdates
import numpy as np
import pandas as pd

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QWidget, QFileDialog, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QGridLayout, QTableWidget, QTableWidgetItem, QMessageBox, QFrame,
    QComboBox, QProgressBar
)

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

# Новая универсальная предиктор
from src.forecasting.predictor import ElectricityPredictor


THEME = {
    "bg":     "#0B0F19",
    "panel":  "#0F172A",
    "card":   "#111827",
    "card2":  "#0B1220",
    "stroke": "#243041",
    "muted":  "#94A3B8",
    "text":   "#E5E7EB",
    "accent": "#3B82F6",
    "warn":   "#F59E0B",
    "good":   "#22C55E",
}

HORIZON_HOURS = {
    "1 день":   24,
    "1 неделя": 24 * 7,
    "1 месяц":  24 * 30,
    "1 год":    24 * 365,
}

HISTORY_TAIL = {
    "Часы":    168,
    "Дни":     120,
    "Недели":   60,
    "Месяцы":   36,
    "Годы":     10,
}

DT_FORMAT = {
    "Часы":   lambda dt: dt.strftime("%d.%m.%Y %H:%M"),
    "Дни":    lambda dt: dt.strftime("%d.%m.%Y"),
    "Недели": lambda dt: f"Неделя {dt.strftime('%W')} ({dt.strftime('%d.%m.%Y')})",
    "Месяцы": lambda dt: dt.strftime("%m.%Y"),
    "Годы":   lambda dt: dt.strftime("%Y"),
}


# =====================================================================
# Фоновый поток прогноза
# =====================================================================
class ForecastWorker(QThread):
    finished = Signal(object, object, bool)   # df, forecast_series, model_loaded
    error = Signal(str)

    def __init__(self, csv_path: str, horizon_hours: int, group_value: str = "DE"):
        super().__init__()
        self.csv_path = csv_path
        self.horizon_hours = horizon_hours
        self.group_value = group_value

    def run(self):
        try:
            df = self._load_csv_flexible(self.csv_path)
            predictor = ElectricityPredictor(group_value=self.group_value)

            forecast_df = predictor.predict(df, horizon_hours=self.horizon_hours)
            forecast_series = forecast_df["forecast_MW"]

            self.finished.emit(df, forecast_series, True)

        except Exception as exc:
            self.error.emit(str(exc))

    def _load_csv_flexible(self, csv_path: str) -> pd.DataFrame:
        df = pd.read_csv(csv_path)
        if df.empty:
            raise ValueError("CSV-файл пустой")

        datetime_col = self._find_datetime_column(df)
        consumption_col = self._find_consumption_column(df)

        df[datetime_col] = pd.to_datetime(df[datetime_col], errors="coerce")
        df = df.dropna(subset=[datetime_col])
        df = df.rename(columns={datetime_col: "Datetime", consumption_col: "consumption_MW"})
        df["consumption_MW"] = pd.to_numeric(df["consumption_MW"], errors="coerce")
        df = df.dropna(subset=["consumption_MW"])
        df = df.drop_duplicates(subset="Datetime", keep="first")
        df = df.sort_values("Datetime").set_index("Datetime")
        df = df.asfreq("h")
        df["consumption_MW"] = df["consumption_MW"].interpolate(method="linear")

        return df

    @staticmethod
    def _find_datetime_column(df: pd.DataFrame) -> str:
        candidates = ["Datetime", "DateTime", "datetime", "date", "Date", "DateUTC", "MTU", "timestamp"]
        for col in candidates:
            if col in df.columns:
                return col
        for col in df.columns:
            if any(k in str(col).lower() for k in ("date", "time", "timestamp")):
                return col
        raise ValueError("Не найдена колонка даты/времени")

    @staticmethod
    def _find_consumption_column(df: pd.DataFrame) -> str:
        candidates = ["consumption_MW", "consumption", "load", "value", "Value", "MW"]
        for col in candidates:
            if col in df.columns:
                return col
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if len(numeric_cols) == 1:
            return numeric_cols[0]
        raise ValueError("Не найдена колонка потребления")


# =====================================================================
# График
# =====================================================================
class PlotWidget(FigureCanvas):
    def __init__(self):
        self.fig = Figure(figsize=(10, 4), dpi=110)
        self.ax = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.fig.set_facecolor(THEME["panel"])
        self.ax.set_facecolor(THEME["card2"])

    def draw_series(self, hist_series: pd.Series, pred_series: pd.Series, title: str):
        self.ax.clear()
        self.ax.plot(hist_series.index, hist_series.values, linewidth=2.6, color=THEME["accent"], label="История")
        self.ax.plot(pred_series.index, pred_series.values, linewidth=3.0, color=THEME["warn"],
                     linestyle="--", marker="o", markersize=4, label="Прогноз")
        self.ax.fill_between(pred_series.index, pred_series.values, alpha=0.12, color=THEME["warn"])

        if len(hist_series) > 0:
            self.ax.axvline(x=hist_series.index[-1], linestyle="--", alpha=0.35, color=THEME["muted"])

        self.ax.set_title(title, color="white", fontsize=13, fontweight="bold", pad=12)
        self.ax.set_xlabel("Дата", color=THEME["muted"])
        self.ax.set_ylabel("МВт", color=THEME["muted"])
        self.ax.tick_params(axis="x", rotation=25, colors=THEME["muted"])
        self.ax.tick_params(axis="y", colors=THEME["muted"])
        self.ax.grid(True, alpha=0.18)

        self.ax.legend(loc="upper left", frameon=False)
        for text in self.ax.get_legend().get_texts():
            text.set_color("white")

        self.fig.tight_layout()
        self.draw()


# =====================================================================
# Главная страница
# =====================================================================
class ForecastPage(QWidget):
    def __init__(self, paths):
        super().__init__()
        self.paths = paths
        self.csv_path = None
        self._worker = None
        self._last_forecast = None
        self._last_df = None

        self._build_ui()
        self._set_default_csv()

    def _build_ui(self):
        self.setStyleSheet(f"background:{THEME['bg']};")

        # Метки
        self.lbl_status = QLabel("—")
        self.lbl_current = QLabel("—")
        self.lbl_avg = QLabel("—")
        self.lbl_range = QLabel("—")
        self.lbl_source = QLabel("Источник: —")
        self.lbl_source.setStyleSheet(f"color:{THEME['muted']};")

        # Кнопки
        self.btn_open = QPushButton("📂 Открыть CSV")
        self.btn_refresh = QPushButton("🔄 Обновить прогноз")
        self.btn_export = QPushButton("💾 Экспорт CSV")
        self.btn_export.setEnabled(False)

        for btn in (self.btn_open, self.btn_refresh, self.btn_export):
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background:{THEME['card']}; border:1px solid {THEME['stroke']};
                    border-radius:10px; padding:7px 14px; color:white; font-weight:700;
                }}
                QPushButton:hover {{ background:{THEME['panel']}; }}
            """)

        # Комбобоксы
        self.cmb_horizon = QComboBox()
        self.cmb_horizon.addItems(list(HORIZON_HOURS.keys()))
        self.cmb_horizon.setCurrentText("1 неделя")

        self.cmb_view = QComboBox()
        self.cmb_view.addItems(list(HISTORY_TAIL.keys()))
        self.cmb_view.setCurrentText("Дни")

        # Прогресс
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setVisible(False)
        self.progress.setFixedHeight(4)
        self.progress.setStyleSheet(f"""
            QProgressBar {{ background:{THEME['card2']}; border-radius:2px; }}
            QProgressBar::chunk {{ background:{THEME['accent']}; }}
        """)

        # График и таблица
        self.plot = PlotWidget()
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Период", "Прогноз, МВт"])
        self.table.horizontalHeader().setStretchLastSection(True)

        # Вёрстка (оставлена почти как у тебя)
        main = QVBoxLayout(self)
        main.setContentsMargins(18, 18, 18, 18)
        main.setSpacing(14)

        # Шапка
        top = QHBoxLayout()
        title = QLabel("Система прогнозирования энергопотребления")
        title.setStyleSheet("color:white; font-size:24px; font-weight:800;")
        top.addWidget(title)
        top.addStretch(1)
        top.addWidget(QLabel("Горизонт:"))
        top.addWidget(self.cmb_horizon)
        top.addWidget(QLabel("Показ:"))
        top.addWidget(self.cmb_view)
        top.addWidget(self.btn_open)
        top.addWidget(self.btn_refresh)
        top.addWidget(self.btn_export)
        main.addLayout(top)
        main.addWidget(self.progress)

        # Карточки
        cards = QGridLayout()
        cards.addWidget(self._make_card("Статус модели", self.lbl_status), 0, 0)
        cards.addWidget(self._make_card("Текущее потребление", self.lbl_current), 0, 1)
        cards.addWidget(self._make_card("Среднее за прогноз", self.lbl_avg), 0, 2)
        cards.addWidget(self._make_card("Диапазон данных", self.lbl_range), 0, 3)
        main.addLayout(cards)

        # График
        plot_frame = QFrame()
        plot_frame.setStyleSheet(f"background:{THEME['panel']}; border:1px solid {THEME['stroke']}; border-radius:18px;")
        plot_layout = QVBoxLayout(plot_frame)
        plot_layout.addWidget(QLabel("📈 История и прогноз"))
        plot_layout.addWidget(self.plot)
        main.addWidget(plot_frame, stretch=1)

        # Таблица
        table_frame = QFrame()
        table_frame.setStyleSheet(f"background:{THEME['panel']}; border:1px solid {THEME['stroke']}; border-radius:18px;")
        table_layout = QVBoxLayout(table_frame)
        table_layout.addWidget(QLabel("🧾 Значения прогноза"))
        table_layout.addWidget(self.table)
        main.addWidget(table_frame)

        # Сигналы
        self.btn_open.clicked.connect(self.open_csv)
        self.btn_refresh.clicked.connect(self.refresh)
        self.btn_export.clicked.connect(self.export_csv)
        self.cmb_horizon.currentIndexChanged.connect(self.refresh)
        self.cmb_view.currentIndexChanged.connect(self._redraw_existing)

    def _make_card(self, title: str, value_label: QLabel):
        widget = QFrame()
        widget.setStyleSheet(f"background:{THEME['card']}; border:1px solid {THEME['stroke']}; border-radius:16px;")
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.addWidget(QLabel(title))
        layout.addWidget(value_label)
        return widget

    def _set_default_csv(self):
        default_csv = self.paths.processed_data_dir / "entsoe_timeseries_2025_hourly.csv"
        if default_csv.exists():
            self.csv_path = str(default_csv)
            self.lbl_source.setText(f"Источник: {default_csv.name}")

    def _get_horizon_hours(self) -> int:
        return HORIZON_HOURS.get(self.cmb_horizon.currentText(), 168)

    def _set_controls_enabled(self, enabled: bool):
        for w in (self.btn_open, self.btn_refresh, self.cmb_horizon, self.cmb_view):
            w.setEnabled(enabled)
        self.btn_export.setEnabled(enabled and self._last_forecast is not None)

    def open_csv(self):
        path, _ = QFileDialog.getOpenFileName(self, "Выберите CSV", "", "CSV files (*.csv)")
        if path:
            self.csv_path = path
            self.lbl_source.setText(f"Источник: {Path(path).name}")
            self.refresh()

    def refresh(self):
        if not self.csv_path or not Path(self.csv_path).exists():
            QMessageBox.warning(self, "Нет данных", "Сначала выберите CSV файл.")
            return

        self._set_controls_enabled(False)
        self.progress.setVisible(True)

        self._worker = ForecastWorker(
            csv_path=self.csv_path,
            horizon_hours=self._get_horizon_hours(),
            group_value="DE"
        )
        self._worker.finished.connect(self._on_forecast_done)
        self._worker.error.connect(self._on_forecast_error)
        self._worker.start()

    def _on_forecast_done(self, df: pd.DataFrame, forecast_hourly: pd.Series, model_loaded: bool):
        self.progress.setVisible(False)
        self._set_controls_enabled(True)

        self._last_df = df
        self._last_forecast = forecast_hourly

        self.lbl_status.setText("✅ Загружена" if model_loaded else "⚠️ Демо-режим")
        self.lbl_current.setText(f"{df['consumption_MW'].iloc[-1]:.0f} МВт")
        self.lbl_avg.setText(f"{forecast_hourly.mean():.0f} МВт")
        self.lbl_range.setText(f"{df.index[0].strftime('%d.%m.%Y')} – {df.index[-1].strftime('%d.%m.%Y')}")

        self._redraw_existing()

    def _on_forecast_error(self, message: str):
        self.progress.setVisible(False)
        self._set_controls_enabled(True)
        QMessageBox.critical(self, "Ошибка", message)

    def _redraw_existing(self):
        if self._last_forecast is None or self._last_df is None:
            return
        view_mode = self.cmb_view.currentText()
        forecast_view = aggregate_forecast(self._last_forecast, view_mode)   # если функция осталась
        history_view = aggregate_forecast(self._last_df["consumption_MW"], view_mode)
        hist_plot = history_view.tail(HISTORY_TAIL.get(view_mode, 60))

        self.plot.draw_series(hist_plot, forecast_view, f"Прогноз: {self.cmb_horizon.currentText()} ({view_mode})")
        self._fill_table(forecast_view, view_mode)

    def _fill_table(self, forecast_view: pd.Series, view_mode: str):
        fmt = DT_FORMAT.get(view_mode, lambda dt: str(dt))
        self.table.setRowCount(0)
        for dt, val in forecast_view.items():
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(fmt(dt)))
            self.table.setItem(row, 1, QTableWidgetItem(f"{float(val):.0f}"))
        self.table.resizeColumnsToContents()

    def export_csv(self):
        if self._last_forecast is None:
            QMessageBox.warning(self, "Нет данных", "Сначала постройте прогноз.")
            return
        # ... (твой код экспорта можно оставить как был)
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить прогноз", "forecast.csv", "CSV files (*.csv)")
        if path:
            view_mode = self.cmb_view.currentText()
            forecast_view = aggregate_forecast(self._last_forecast, view_mode)
            fmt = DT_FORMAT.get(view_mode, lambda dt: str(dt))
            rows = [{"Период": fmt(dt), "Прогноз_МВт": round(float(val), 2)} for dt, val in forecast_view.items()]
            pd.DataFrame(rows).to_csv(path, index=False, encoding="utf-8-sig")
            QMessageBox.information(self, "Готово", f"Файл сохранён:\n{path}")


# Для совместимости со старым кодом (если где-то используется)
def aggregate_forecast(series: pd.Series, mode: str = "Часы") -> pd.Series:
    if mode == "Часы":
        return series
    elif mode == "Дни":
        return series.resample("D").mean()
    elif mode == "Недели":
        return series.resample("W").mean()
    elif mode == "Месяцы":
        return series.resample("ME").mean()
    elif mode == "Годы":
        return series.resample("YE").mean()
    return series