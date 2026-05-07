"""Shared visual theme + small reusable widget builders for all pages."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout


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
    "bad":    "#EF4444",
}


def page_bg_style() -> str:
    return f"background:{THEME['bg']};"


def card_style() -> str:
    return f"background:{THEME['card']}; border:1px solid {THEME['stroke']}; border-radius:16px;"


def panel_style() -> str:
    return f"background:{THEME['panel']}; border:1px solid {THEME['stroke']}; border-radius:18px;"


def section_label(text: str) -> QLabel:
    label = QLabel(text)
    label.setStyleSheet(f"color:{THEME['text']}; font-size:14px; font-weight:700; padding:0 0 6px 4px;")
    return label


def title_label(text: str) -> QLabel:
    label = QLabel(text)
    label.setStyleSheet("color:white; font-size:24px; font-weight:800;")
    return label


def muted_label(text: str) -> QLabel:
    label = QLabel(text)
    label.setStyleSheet(f"color:{THEME['muted']};")
    return label


def metric_card(title: str, value: str, *, accent: Optional[str] = None) -> QFrame:
    """A small KPI card with a title and a big value."""
    frame = QFrame()
    frame.setStyleSheet(card_style())
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(16, 12, 16, 12)

    title_lbl = QLabel(title)
    title_lbl.setStyleSheet(f"color:{THEME['muted']}; font-size:12px; font-weight:600;")
    value_lbl = QLabel(value)
    value_color = accent or THEME["text"]
    value_lbl.setStyleSheet(f"color:{value_color}; font-size:20px; font-weight:800;")
    value_lbl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

    layout.addWidget(title_lbl)
    layout.addWidget(value_lbl)
    layout.addStretch(1)
    return frame


def primary_button(text: str) -> QPushButton:
    btn = QPushButton(text)
    btn.setCursor(Qt.PointingHandCursor)
    btn.setStyleSheet(
        f"""
        QPushButton {{
            background:{THEME['card']}; border:1px solid {THEME['stroke']};
            border-radius:10px; padding:8px 16px; color:white; font-weight:700;
        }}
        QPushButton:hover {{ background:{THEME['panel']}; }}
        QPushButton:disabled {{ color:{THEME['muted']}; }}
        """
    )
    return btn
