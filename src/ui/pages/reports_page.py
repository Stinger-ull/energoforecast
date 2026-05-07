"""Reports page — view training-history images from the artifacts/reports folder."""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from src.core.path import AppPaths
from src.ui.theme import (
    THEME,
    muted_label,
    panel_style,
    primary_button,
    section_label,
    title_label,
)


class ReportsPage(QWidget):
    def __init__(self, paths: Optional[AppPaths] = None) -> None:
        super().__init__()
        self.paths = paths or AppPaths.make()
        self._image_paths: List[Path] = []
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        self.setStyleSheet(f"background:{THEME['bg']};")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 18, 18, 18)
        outer.setSpacing(14)

        header = QHBoxLayout()
        header.addWidget(title_label("Отчёты"))
        header.addStretch(1)
        self.btn_refresh = primary_button("🔄 Обновить")
        self.btn_refresh.clicked.connect(self.refresh)
        header.addWidget(self.btn_refresh)
        outer.addLayout(header)

        self.lbl_source = muted_label("Источник: artifacts/reports")
        outer.addWidget(self.lbl_source)

        body = QHBoxLayout()
        body.setSpacing(12)

        list_frame = QFrame()
        list_frame.setStyleSheet(panel_style())
        list_frame.setFixedWidth(280)
        list_layout = QVBoxLayout(list_frame)
        list_layout.setContentsMargins(16, 14, 16, 14)
        list_layout.addWidget(section_label("Файлы"))
        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet(
            f"QListWidget {{ background:{THEME['card2']}; color:{THEME['text']}; "
            f"border:none; border-radius:10px; padding:6px; }}"
            f"QListWidget::item {{ padding:6px; }}"
            f"QListWidget::item:selected {{ background:{THEME['accent']}; color:white; }}"
        )
        self.list_widget.itemClicked.connect(self._on_select)
        list_layout.addWidget(self.list_widget)
        body.addWidget(list_frame)

        view_frame = QFrame()
        view_frame.setStyleSheet(panel_style())
        view_layout = QVBoxLayout(view_frame)
        view_layout.setContentsMargins(20, 16, 20, 16)
        view_layout.addWidget(section_label("Просмотр"))

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("background:transparent; border:none;")
        self.image_label = QLabel("Выберите отчёт слева")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet(f"color:{THEME['muted']}; font-size:13px; padding:40px;")
        self.scroll.setWidget(self.image_label)
        view_layout.addWidget(self.scroll, stretch=1)
        body.addWidget(view_frame, stretch=1)

        outer.addLayout(body, stretch=1)

    def refresh(self) -> None:
        self.list_widget.clear()
        self._image_paths = sorted(
            list(self.paths.reports_dir.glob("*.png"))
            + list(self.paths.reports_dir.glob("*.jpg"))
            + list(self.paths.reports_dir.glob("*.jpeg"))
        )
        self.lbl_source.setText(
            f"Источник: artifacts/reports ({len(self._image_paths)} файла(ов))"
        )
        for p in self._image_paths:
            item = QListWidgetItem(p.name)
            item.setData(Qt.UserRole, str(p))
            self.list_widget.addItem(item)
        if self._image_paths:
            self.list_widget.setCurrentRow(0)
            self._show_image(self._image_paths[0])
        else:
            self.image_label.setText(
                "Нет отчётов. После обучения появятся `training_history_*.png`."
            )
            self.image_label.setPixmap(QPixmap())

    def _on_select(self, item: QListWidgetItem) -> None:
        path = Path(item.data(Qt.UserRole))
        if path.exists():
            self._show_image(path)

    def _show_image(self, path: Path) -> None:
        pix = QPixmap(str(path))
        if pix.isNull():
            self.image_label.setText(f"Не удалось загрузить: {path.name}")
            self.image_label.setPixmap(QPixmap())
            return
        # Scale down to fit the viewport while preserving aspect.
        viewport_width = max(self.scroll.viewport().width() - 20, 400)
        if pix.width() > viewport_width:
            pix = pix.scaledToWidth(viewport_width, Qt.SmoothTransformation)
        self.image_label.setPixmap(pix)
        self.image_label.setText("")
