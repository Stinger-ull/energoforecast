"""Overview page — project description and headline KPIs."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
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
    section_label,
    title_label,
)


_DESCRIPTION = (
    "<p>Дипломный проект <b>EnergoForecast</b> — настольное приложение для "
    "почасового прогнозирования потребления электроэнергии на основе "
    "рекуррентных нейронных сетей (LSTM, GRU) и архитектуры Transformer.</p>"
    "<p>Используются почасовые данные ENTSO-E по Германии. Модель прогнозирует "
    "одновременно 24 часа вперёд, обучается на честном chronological-сплите "
    "(70/15/15) без утечки данных. Сравнивается с baseline-моделями: "
    "<i>naive last</i>, <i>seasonal naive (24ч / 168ч)</i>, "
    "<i>moving average</i>, <i>hour-of-week mean</i>.</p>"
    "<p>Дополнительные признаки: циклические компоненты времени (час, день "
    "недели, месяц), выходные и государственные праздники Германии, "
    "опционально историческая погода через Open-Meteo Archive.</p>"
)


_FEATURES = [
    ("Forecast", "интерактивный прогноз на 1 день / неделю / месяц / год"),
    ("Analytics", "сезонность по часам и дням недели, STL-разложение"),
    ("Data", "просмотр и описательная статистика входных данных"),
    ("Model", "сравнение моделей по MAE / RMSE / MAPE / sMAPE / R²"),
    ("Reports", "графики обучения и метрик из артефактов"),
    ("Architecture", "схема пайплайна и описание моделей"),
]


class OverviewPage(QWidget):
    def __init__(self, paths: Optional[AppPaths] = None) -> None:
        super().__init__()
        self.paths = paths or AppPaths.make()
        self._build_ui()

    def _build_ui(self) -> None:
        self.setStyleSheet(f"background:{THEME['bg']};")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 18, 18, 18)
        outer.setSpacing(14)

        outer.addWidget(title_label("Обзор проекта"))
        outer.addWidget(muted_label("Прогнозирование потребления электроэнергии нейронными сетями"))

        outer.addLayout(self._build_kpi_row())
        outer.addWidget(self._build_description())
        outer.addWidget(self._build_features_grid())
        outer.addStretch(1)

    def _build_kpi_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(12)

        n_rows: str = "—"
        date_range: str = "—"
        consumption_avg: str = "—"

        csv_path = self.paths.processed_data_dir / "entsoe_timeseries_2025_hourly.csv"
        if csv_path.exists():
            try:
                df = load_consumption_csv(csv_path)
                n_rows = f"{len(df):,}".replace(",", " ")
                date_range = f"{df.index.min():%d.%m.%Y} – {df.index.max():%d.%m.%Y}"
                consumption_avg = f"{df['consumption_MW'].mean():,.0f} МВт".replace(",", " ")
            except Exception:
                pass

        models = sorted(self.paths.models_dir.glob("*.keras"))
        models_trained = str(len(models))

        row.addWidget(metric_card("Записей в данных", n_rows, accent=THEME["accent"]))
        row.addWidget(metric_card("Период данных", date_range))
        row.addWidget(metric_card("Среднее потребление", consumption_avg, accent=THEME["good"]))
        row.addWidget(metric_card("Обучено моделей", models_trained, accent=THEME["warn"]))
        return row

    def _build_description(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(panel_style())
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.addWidget(section_label("О проекте"))

        text = QLabel(_DESCRIPTION)
        text.setTextFormat(Qt.RichText)
        text.setWordWrap(True)
        text.setStyleSheet(f"color:{THEME['text']}; font-size:13px;")
        layout.addWidget(text)
        return frame

    def _build_features_grid(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(panel_style())
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.addWidget(section_label("Разделы приложения"))

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(10)
        for i, (name, desc) in enumerate(_FEATURES):
            tile = QFrame()
            tile.setStyleSheet(
                f"background:{THEME['card']}; border:1px solid {THEME['stroke']}; "
                f"border-radius:14px;"
            )
            tile_layout = QVBoxLayout(tile)
            tile_layout.setContentsMargins(14, 12, 14, 12)
            n = QLabel(name)
            n.setStyleSheet(f"color:{THEME['accent']}; font-weight:800;")
            d = QLabel(desc)
            d.setStyleSheet(f"color:{THEME['text']}; font-size:12px;")
            d.setWordWrap(True)
            tile_layout.addWidget(n)
            tile_layout.addWidget(d)
            grid.addWidget(tile, i // 3, i % 3)

        layout.addLayout(grid)
        return frame
