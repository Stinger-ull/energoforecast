"""Model page — comparison table of all trained models and baselines."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.core.path import AppPaths
from src.ui.theme import (
    THEME,
    metric_card,
    muted_label,
    panel_style,
    primary_button,
    section_label,
    title_label,
)


_METRIC_LABELS = (
    ("mae", "MAE, МВт"),
    ("rmse", "RMSE, МВт"),
    ("mape", "MAPE, %"),
    ("smape", "sMAPE, %"),
    ("r2", "R²"),
)


def _table_style() -> str:
    return (
        f"QTableWidget {{ background:{THEME['card2']}; color:{THEME['text']}; "
        f"border:none; gridline-color:{THEME['stroke']}; }}"
        f"QHeaderView::section {{ background:{THEME['panel']}; color:{THEME['muted']}; "
        f"border:none; padding:6px; font-weight:700; }}"
    )


class ModelPage(QWidget):
    def __init__(self, paths: Optional[AppPaths] = None) -> None:
        super().__init__()
        self.paths = paths or AppPaths.make()
        self._summary: Optional[Dict[str, Any]] = None
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        self.setStyleSheet(f"background:{THEME['bg']};")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 18, 18, 18)
        outer.setSpacing(14)

        header = QHBoxLayout()
        header.addWidget(title_label("Сравнение моделей"))
        header.addStretch(1)
        self.btn_refresh = primary_button("🔄 Обновить")
        self.btn_refresh.clicked.connect(self.refresh)
        header.addWidget(self.btn_refresh)
        outer.addLayout(header)

        self.lbl_source = muted_label("Источник: —")
        outer.addWidget(self.lbl_source)

        self.kpi_layout = QHBoxLayout()
        self.kpi_layout.setSpacing(12)
        outer.addLayout(self.kpi_layout)

        comp_frame = QFrame()
        comp_frame.setStyleSheet(panel_style())
        comp_layout = QVBoxLayout(comp_frame)
        comp_layout.setContentsMargins(20, 16, 20, 16)
        comp_layout.addWidget(section_label("Метрики на тестовой выборке"))

        self.table = QTableWidget(0, 1 + len(_METRIC_LABELS))
        headers = ["Модель"] + [label for _, label in _METRIC_LABELS]
        self.table.setHorizontalHeaderLabels(headers)
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        for i in range(1, self.table.columnCount()):
            self.table.horizontalHeader().setSectionResizeMode(i, QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setStyleSheet(_table_style())

        comp_layout.addWidget(self.table)
        outer.addWidget(comp_frame, stretch=1)

        info_frame = QFrame()
        info_frame.setStyleSheet(panel_style())
        info_layout = QVBoxLayout(info_frame)
        info_layout.setContentsMargins(20, 16, 20, 16)
        info_layout.addWidget(section_label("О сравнении"))
        info_text = QLabel(
            "<p>Все нейросетевые модели обучены на одинаковом chronological-сплите "
            "70/15/15 без перемешивания. Скейлеры строятся <b>только по train</b> "
            "— это исключает утечку данных. Метрики посчитаны на test-выборке, "
            "которой модель не видела.</p>"
            "<p>Любая нейросеть должна уверенно превосходить <i>seasonal_naive</i> "
            "(особенно недельный, 168ч) — это считается минимально осмысленным "
            "результатом для почасового прогноза электропотребления.</p>"
        )
        info_text.setTextFormat(Qt.RichText)
        info_text.setWordWrap(True)
        info_text.setStyleSheet(f"color:{THEME['text']}; font-size:13px;")
        info_layout.addWidget(info_text)
        outer.addWidget(info_frame)

    def refresh(self) -> None:
        summary_path = self._find_summary_path()
        if summary_path is None:
            self._render_empty()
            return
        try:
            self._summary = json.loads(summary_path.read_text())
            self.lbl_source.setText(f"Источник: {summary_path.name}")
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка чтения", str(exc))
            self._render_empty()
            return
        self._render_kpis(self._summary)
        self._render_table(self._summary)

    def _find_summary_path(self) -> Optional[Path]:
        candidates = sorted(self.paths.reports_dir.glob("training_summary_*.json"))
        return candidates[-1] if candidates else None

    def _render_empty(self) -> None:
        self.lbl_source.setText(
            "Источник: —. Запустите `python -m src.training.train_all` чтобы получить метрики."
        )
        self.table.setRowCount(0)
        self._render_kpis(None)

    def _render_kpis(self, summary: Optional[Dict[str, Any]]) -> None:
        while self.kpi_layout.count():
            item = self.kpi_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        if summary is None:
            self.kpi_layout.addWidget(metric_card("Лучшая модель", "—"))
            self.kpi_layout.addWidget(metric_card("MAE, МВт", "—"))
            self.kpi_layout.addWidget(metric_card("MAPE, %", "—"))
            self.kpi_layout.addWidget(metric_card("Бьёт ли seasonal_naive_168h", "—"))
            return

        rows = self._collect_rows(summary)
        # Lower MAE is better.
        nn_rows = [r for r in rows if not r["is_baseline"]]
        if nn_rows:
            best = min(nn_rows, key=lambda r: r["metrics"].get("mae", float("inf")))
        else:
            best = min(rows, key=lambda r: r["metrics"].get("mae", float("inf"))) if rows else None

        baseline_mae: Optional[float] = None
        for r in rows:
            if r["name"] == "seasonal_naive_168h":
                baseline_mae = r["metrics"].get("mae")
                break

        if best is None:
            self.kpi_layout.addWidget(metric_card("Лучшая модель", "—"))
            self.kpi_layout.addWidget(metric_card("MAE, МВт", "—"))
            self.kpi_layout.addWidget(metric_card("MAPE, %", "—"))
            self.kpi_layout.addWidget(metric_card("Бьёт ли seasonal_naive_168h", "—"))
            return

        beats = "—"
        accent = THEME["muted"]
        if baseline_mae is not None and best["metrics"].get("mae") is not None:
            best_mae = best["metrics"]["mae"]
            beats = "Да" if best_mae < baseline_mae else "Нет"
            accent = THEME["good"] if best_mae < baseline_mae else THEME["bad"]

        self.kpi_layout.addWidget(
            metric_card("Лучшая модель", best["name"], accent=THEME["accent"])
        )
        self.kpi_layout.addWidget(
            metric_card("MAE, МВт", _fmt(best["metrics"].get("mae"), digits=1), accent=THEME["good"])
        )
        self.kpi_layout.addWidget(
            metric_card("MAPE, %", _fmt(best["metrics"].get("mape"), digits=2), accent=THEME["warn"])
        )
        self.kpi_layout.addWidget(
            metric_card("Бьёт seasonal_naive_168h", beats, accent=accent)
        )

    def _render_table(self, summary: Dict[str, Any]) -> None:
        rows = self._collect_rows(summary)
        # Sort: NN models first (by MAE asc), then baselines (by MAE asc).
        rows.sort(key=lambda r: (r["is_baseline"], r["metrics"].get("mae", float("inf"))))

        self.table.setRowCount(len(rows))
        best_mae = min(
            (r["metrics"].get("mae", float("inf")) for r in rows if not r["is_baseline"]),
            default=float("inf"),
        )

        for row_idx, r in enumerate(rows):
            name_item = QTableWidgetItem(r["name"])
            if r["is_baseline"]:
                name_item.setForeground(QBrush(QColor(THEME["muted"])))
            self.table.setItem(row_idx, 0, name_item)
            for col_idx, (key, _label) in enumerate(_METRIC_LABELS, start=1):
                val = r["metrics"].get(key)
                digits = 3 if key == "r2" else (2 if key in ("mape", "smape") else 1)
                item = QTableWidgetItem(_fmt(val, digits=digits))
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                if key == "mae" and not r["is_baseline"] and val is not None and val == best_mae:
                    item.setForeground(QBrush(QColor(THEME["good"])))
                self.table.setItem(row_idx, col_idx, item)

    @staticmethod
    def _collect_rows(summary: Dict[str, Any]) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        for m in summary.get("models", []):
            rows.append(
                {
                    "name": m["name"],
                    "is_baseline": False,
                    "metrics": m.get("test_metrics", {}),
                }
            )
        for b in summary.get("baselines", []):
            rows.append(
                {
                    "name": b["name"],
                    "is_baseline": True,
                    "metrics": b.get("metrics", {}),
                }
            )
        return rows


def _fmt(value: Any, *, digits: int = 2) -> str:
    if value is None:
        return "—"
    try:
        f = float(value)
    except (TypeError, ValueError):
        return "—"
    if f != f:  # NaN
        return "—"
    return f"{f:,.{digits}f}".replace(",", " ")
