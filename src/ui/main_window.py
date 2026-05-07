from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QPushButton, QStackedWidget, QLabel, QFrame
)

from src.core.path import AppPaths

from src.ui.pages.overview_page import OverviewPage
from src.ui.pages.forecast_page import ForecastPage
from src.ui.pages.analytics_page import AnalyticsPage
from src.ui.pages.data_page import DataPage
from src.ui.pages.model_page import ModelPage
from src.ui.pages.reports_page import ReportsPage
from src.ui.pages.architecture_page import ArchitecturePage


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Energy Forecast System")
        self.resize(1360, 860)

        # Единые пути приложения
        self.paths = AppPaths.make()

        root = QWidget()
        root.setStyleSheet("background:#0B0F19; color:#E5E7EB;")
        self.setCentralWidget(root)

        layout = QHBoxLayout(root)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # ---------------- Sidebar ----------------
        sidebar = QFrame()
        sidebar.setFixedWidth(240)
        sidebar.setStyleSheet(
            "background:#0F172A; border:1px solid #243041; border-radius:18px;"
        )

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(14, 14, 14, 14)
        sidebar_layout.setSpacing(10)

        title = QLabel("EnergoForecast")
        title.setStyleSheet("font-size:18px; font-weight:900;")
        sidebar_layout.addWidget(title)

        def make_nav_button(text: str) -> QPushButton:
            button = QPushButton(text)
            button.setCursor(Qt.PointingHandCursor)
            button.setStyleSheet("""
                QPushButton {
                    text-align: left;
                    padding: 10px 12px;
                    border-radius: 12px;
                    background: #0B1220;
                    border: 1px solid #243041;
                    font-weight: 700;
                }
                QPushButton:hover {
                    background: #111827;
                }
            """)
            return button

        self.btn_overview = make_nav_button("1) Overview")
        self.btn_forecast = make_nav_button("2) Forecast")
        self.btn_analytics = make_nav_button("3) Analytics")
        self.btn_data = make_nav_button("4) Data")
        self.btn_model = make_nav_button("5) Model")
        self.btn_reports = make_nav_button("6) Reports")
        self.btn_arch = make_nav_button("7) Architecture")

        for button in [
            self.btn_overview,
            self.btn_forecast,
            self.btn_analytics,
            self.btn_data,
            self.btn_model,
            self.btn_reports,
            self.btn_arch,
        ]:
            sidebar_layout.addWidget(button)

        sidebar_layout.addStretch(1)
        layout.addWidget(sidebar)

        # ---------------- Pages ----------------
        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background:transparent;")

        self.page_overview = OverviewPage(self.paths)
        self.page_forecast = ForecastPage(self.paths)
        self.page_analytics = AnalyticsPage(self.paths)
        self.page_data = DataPage(self.paths)
        self.page_model = ModelPage(self.paths)
        self.page_reports = ReportsPage(self.paths)
        self.page_arch = ArchitecturePage(self.paths)

        self.stack.addWidget(self.page_overview)   # 0
        self.stack.addWidget(self.page_forecast)   # 1
        self.stack.addWidget(self.page_analytics)  # 2
        self.stack.addWidget(self.page_data)       # 3
        self.stack.addWidget(self.page_model)      # 4
        self.stack.addWidget(self.page_reports)    # 5
        self.stack.addWidget(self.page_arch)       # 6

        layout.addWidget(self.stack, 1)

        # ---------------- Routing ----------------
        self.btn_overview.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        self.btn_forecast.clicked.connect(lambda: self.stack.setCurrentIndex(1))
        self.btn_analytics.clicked.connect(lambda: self.stack.setCurrentIndex(2))
        self.btn_data.clicked.connect(lambda: self.stack.setCurrentIndex(3))
        self.btn_model.clicked.connect(lambda: self.stack.setCurrentIndex(4))
        self.btn_reports.clicked.connect(lambda: self.stack.setCurrentIndex(5))
        self.btn_arch.clicked.connect(lambda: self.stack.setCurrentIndex(6))

        # Стартовая страница
        self.stack.setCurrentIndex(1)
