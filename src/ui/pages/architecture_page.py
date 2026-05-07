"""Architecture page — describes the data + model pipeline at a glance."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from src.core.path import AppPaths
from src.ui.theme import (
    THEME,
    muted_label,
    panel_style,
    section_label,
    title_label,
)


_PIPELINE = [
    ("1", "Загрузка данных", "ENTSO-E hourly load → CSV (UTC, МВт)"),
    ("2", "Предобработка", "Парсинг даты, дедупликация, asfreq('h'), линейная интерполяция"),
    ("3", "Feature engineering", "Циклические (час, день недели, месяц), календарные (выходные/праздники), погода (опц.)"),
    ("4", "Chronological split", "70 % train / 15 % val / 15 % test, без перемешивания"),
    ("5", "Масштабирование", "MinMaxScaler, fit ТОЛЬКО на train (без утечки данных)"),
    ("6", "Скользящие окна", "seq_len=168, horizon=24 (одношаговый seq2seq на 24 часа)"),
    ("7", "Обучение", "EarlyStopping, ReduceLROnPlateau, без shuffle"),
    ("8", "Оценка", "MAE / RMSE / MAPE / sMAPE / R² на test, сравнение с baselines"),
    ("9", "Инференс", "Прокат окна на длинный горизонт блоками по 24 часа"),
]


_MODELS = [
    (
        "LSTM",
        "2 слоя LSTM (128 → 64) с Dropout, плотный выход на 24 шага. "
        "Классика для последовательных данных.",
    ),
    (
        "GRU",
        "Облегчённая альтернатива LSTM: ~25 % меньше параметров и быстрее на CPU.",
    ),
    (
        "Transformer (encoder)",
        "Multi-head self-attention + feed-forward, 2 блока, GAP, Dense. "
        "Современный baseline для длинных зависимостей.",
    ),
]


_BASELINES = [
    ("naive_last", "Прогноз = последнее наблюдённое значение."),
    ("seasonal_naive_24h", "y[t+k] = y[t+k-24]: вчерашний день в этот же час."),
    ("seasonal_naive_168h", "y[t+k] = y[t+k-168]: тот же час прошлой недели."),
    ("moving_avg_24h", "Среднее за последние 24 часа."),
    ("hour_of_week_mean", "Средняя нагрузка по таблице (день недели × час)."),
]


class ArchitecturePage(QWidget):
    def __init__(self, paths: Optional[AppPaths] = None) -> None:
        super().__init__()
        self.paths = paths or AppPaths.make()
        self._build_ui()

    def _build_ui(self) -> None:
        self.setStyleSheet(f"background:{THEME['bg']};")

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(14)

        root.addWidget(title_label("Архитектура"))
        root.addWidget(muted_label("Пайплайн данных и набор моделей"))

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background:transparent; border:none;")

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(14)
        layout.setContentsMargins(0, 0, 0, 0)

        layout.addWidget(self._build_pipeline_panel())
        layout.addWidget(self._build_models_panel())
        layout.addWidget(self._build_baselines_panel())
        layout.addWidget(self._build_decisions_panel())
        layout.addStretch(1)

        scroll.setWidget(container)
        root.addWidget(scroll, stretch=1)

    def _build_pipeline_panel(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(panel_style())
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.addWidget(section_label("Пайплайн обработки"))

        grid = QGridLayout()
        grid.setSpacing(10)
        for i, (idx, title, desc) in enumerate(_PIPELINE):
            tile = QFrame()
            tile.setStyleSheet(
                f"background:{THEME['card']}; border:1px solid {THEME['stroke']}; "
                f"border-radius:14px;"
            )
            tile_layout = QVBoxLayout(tile)
            tile_layout.setContentsMargins(14, 12, 14, 12)
            head = QLabel(f"{idx}. {title}")
            head.setStyleSheet(f"color:{THEME['accent']}; font-weight:800; font-size:13px;")
            body = QLabel(desc)
            body.setStyleSheet(f"color:{THEME['text']}; font-size:12px;")
            body.setWordWrap(True)
            tile_layout.addWidget(head)
            tile_layout.addWidget(body)
            grid.addWidget(tile, i // 3, i % 3)
        layout.addLayout(grid)
        return frame

    def _build_models_panel(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(panel_style())
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.addWidget(section_label("Нейросетевые модели"))
        for name, desc in _MODELS:
            row = QHBoxLayout()
            tag = QLabel(name)
            tag.setStyleSheet(
                f"color:white; background:{THEME['accent']}; border-radius:8px; "
                f"padding:4px 10px; font-weight:800;"
            )
            tag.setFixedWidth(180)
            tag.setAlignment(Qt.AlignCenter)
            text = QLabel(desc)
            text.setStyleSheet(f"color:{THEME['text']}; font-size:13px;")
            text.setWordWrap(True)
            row.addWidget(tag)
            row.addWidget(text, stretch=1)
            wrapper = QFrame()
            wrapper.setStyleSheet("background:transparent;")
            wrapper.setLayout(row)
            layout.addWidget(wrapper)
        return frame

    def _build_baselines_panel(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(panel_style())
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.addWidget(section_label("Baseline-модели"))
        for name, desc in _BASELINES:
            row = QHBoxLayout()
            tag = QLabel(name)
            tag.setStyleSheet(
                f"color:white; background:{THEME['warn']}; border-radius:8px; "
                f"padding:4px 10px; font-weight:800;"
            )
            tag.setFixedWidth(180)
            tag.setAlignment(Qt.AlignCenter)
            text = QLabel(desc)
            text.setStyleSheet(f"color:{THEME['text']}; font-size:13px;")
            text.setWordWrap(True)
            row.addWidget(tag)
            row.addWidget(text, stretch=1)
            wrapper = QFrame()
            wrapper.setStyleSheet("background:transparent;")
            wrapper.setLayout(row)
            layout.addWidget(wrapper)
        return frame

    def _build_decisions_panel(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(panel_style())
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.addWidget(section_label("Ключевые решения"))
        text = QLabel(
            "<ul>"
            "<li><b>Seq2seq на 24 шага</b>: модель выдаёт сразу 24 значения, а не "
            "одно. Длинный горизонт получаем прокатом окна блоками по 24 часа — "
            "это в десятки раз быстрее, чем рекурсия по одному часу.</li>"
            "<li><b>Никаких хардкод-клипов</b>: убраны искусственные ограничения "
            "вида <code>clip(0.7×mean, 1.6×mean)</code>, которые маскировали ошибки.</li>"
            "<li><b>Скейлеры обучаются только на train</b>: исключает утечку "
            "распределения test/val в нормировку.</li>"
            "<li><b>Сравнение с baseline</b>: любая нейросеть обязана уверенно "
            "превосходить <i>seasonal_naive_168h</i>, иначе модель не имеет смысла.</li>"
            "</ul>"
        )
        text.setTextFormat(Qt.RichText)
        text.setWordWrap(True)
        text.setStyleSheet(f"color:{THEME['text']}; font-size:13px;")
        layout.addWidget(text)
        return frame
