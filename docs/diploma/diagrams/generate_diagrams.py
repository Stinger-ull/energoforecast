"""Generate UML and architecture diagrams for the diploma report.

Produces PNG files in the same folder. Run from repo root:
    python -m docs.diploma.diagrams.generate_diagrams
or directly:
    python docs/diploma/diagrams/generate_diagrams.py
"""

from __future__ import annotations

from pathlib import Path

from graphviz import Digraph, Graph

OUT_DIR = Path(__file__).parent
FONT = "DejaVu Sans"


def _save(g, name: str) -> Path:
    out = OUT_DIR / name
    g.render(filename=out.stem, directory=str(OUT_DIR), format="png", cleanup=True)
    return out.with_suffix(".png")


def use_case_diagram() -> None:
    g = Digraph("use_case", format="png")
    g.attr(rankdir="LR", fontname=FONT, label="Диаграмма прецедентов системы прогнозирования",
           labelloc="t", fontsize="14")
    g.attr("node", fontname=FONT)
    g.attr("edge", fontname=FONT, fontsize="10")

    g.node("user", "Пользователь\n(аналитик)", shape="box",
           style="rounded,filled", fillcolor="#dbe9ff")

    with g.subgraph(name="cluster_sys") as s:
        s.attr(label="Система прогнозирования\nэлектропотребления", style="rounded",
               fontname=FONT, color="#4a6fa5")
        s.attr("node", shape="ellipse", style="filled", fillcolor="#f4f7fb")
        s.node("uc1", "Загрузить набор\nданных")
        s.node("uc2", "Просмотреть\nстатистику данных")
        s.node("uc3", "Анализировать\nсезонность")
        s.node("uc4", "Обучить модель\nLSTM/GRU/Transformer")
        s.node("uc5", "Получить прогноз\nна 24 часа")
        s.node("uc6", "Получить прогноз\nна год (rolling)")
        s.node("uc7", "Сравнить модели\nи базовые методы")
        s.node("uc8", "Выгрузить отчёт\n(CSV/PNG)")
        s.node("uc9", "Просмотреть\nархитектуру моделей")

    for uc in ("uc1", "uc2", "uc3", "uc4", "uc5", "uc6", "uc7", "uc8", "uc9"):
        g.edge("user", uc)

    # include / extend
    g.edge("uc5", "uc4", label="«include»", style="dashed")
    g.edge("uc6", "uc4", label="«include»", style="dashed")
    g.edge("uc7", "uc4", label="«include»", style="dashed")
    g.edge("uc8", "uc7", label="«extend»", style="dashed")

    _save(g, "use_case")


def class_diagram() -> None:
    g = Digraph("class", format="png", node_attr={"shape": "record", "fontname": FONT})
    g.attr(rankdir="TB", fontname=FONT, fontsize="12",
           label="Диаграмма классов прикладного слоя", labelloc="t")
    g.attr("edge", fontname=FONT, fontsize="9")

    g.node("Paths",
           "{Paths|+ root: Path\\l+ data_dir: Path\\l+ models_dir: Path\\l"
           "+ reports_dir: Path\\l+ csv_path: Path\\l|+ ensure_dirs(): None\\l}")
    g.node("Loader",
           "{DataLoader|+ csv_path: Path|"
           "+ load(): DataFrame\\l+ split(df): tuple\\l}")
    g.node("Features",
           "{FeatureBuilder|+ use_calendar: bool\\l+ use_holidays: bool\\l"
           "+ use_weather: bool|+ build(df): DataFrame\\l+ feature_cols(): list\\l}")
    g.node("Splits",
           "{TimeSeriesSplitter|+ train_ratio: float\\l+ val_ratio: float|"
           "+ split(df): tuple\\l+ make_windows(arr, seq_len, h): tuple\\l}")
    g.node("Metrics",
           "{Metrics| |+ mae(y, p): float\\l+ rmse(y, p): float\\l"
           "+ mape(y, p): float\\l+ smape(y, p): float\\l+ r2(y, p): float\\l}")
    g.node("Registry",
           "{ModelRegistry| |+ build(name, **kw): Model\\l}")
    g.node("LSTM",
           "{LSTMModel| |+ build(seq_len, n_features, h): Model\\l}")
    g.node("GRU",
           "{GRUModel| |+ build(seq_len, n_features, h): Model\\l}")
    g.node("Trans",
           "{TransformerModel|+ d_model: int\\l+ n_heads: int|"
           "+ build(seq_len, n_features, h): Model\\l}")
    g.node("Trainer",
           "{Trainer|+ model: Model\\l+ scaler: MinMaxScaler|"
           "+ fit(X, y): History\\l+ evaluate(X, y): dict\\l+ save(path): None\\l}")
    g.node("Baselines",
           "{BaselineEvaluator| |+ naive_last(...): array\\l"
           "+ seasonal_naive(...): array\\l+ moving_avg(...): array\\l}")
    g.node("Predictor",
           "{ConsumptionPredictor|+ model_path: Path\\l+ metadata_path: Path|"
           "+ predict_24h(history): array\\l+ predict_year(history): array\\l}")
    g.node("Weather",
           "{WeatherProvider|+ api_url: str|+ fetch(lat, lon, start, end): DataFrame\\l}")
    g.node("MainWindow",
           "{MainWindow|+ paths: Paths|+ build_pages(): None\\l}")
    g.node("Page",
           "{«abstract» BasePage|+ paths: Paths|+ render(): None\\l}")
    g.node("OverviewPage", "{OverviewPage|+ paths: Paths|+ render(): None\\l}")
    g.node("DataPage", "{DataPage|+ paths: Paths|+ render(): None\\l}")
    g.node("AnalyticsPage", "{AnalyticsPage|+ paths: Paths|+ render(): None\\l}")
    g.node("ModelPage", "{ModelPage|+ paths: Paths|+ render(): None\\l}")
    g.node("ReportsPage", "{ReportsPage|+ paths: Paths|+ render(): None\\l}")
    g.node("ArchitecturePage", "{ArchitecturePage|+ paths: Paths|+ render(): None\\l}")
    g.node("ForecastPage", "{ForecastPage|+ paths: Paths|+ render(): None\\l}")

    # composition / aggregation
    g.edge("Loader", "Paths", label="uses", arrowhead="vee")
    g.edge("Features", "Loader", label="uses", arrowhead="vee")
    g.edge("Splits", "Features", label="uses", arrowhead="vee")
    g.edge("Trainer", "Registry", label="uses", arrowhead="vee")
    g.edge("Registry", "LSTM", arrowhead="empty", style="dashed")
    g.edge("Registry", "GRU", arrowhead="empty", style="dashed")
    g.edge("Registry", "Trans", arrowhead="empty", style="dashed")
    g.edge("Trainer", "Metrics", label="uses", arrowhead="vee")
    g.edge("Trainer", "Splits", label="uses", arrowhead="vee")
    g.edge("Predictor", "Metrics", label="uses", arrowhead="vee")
    g.edge("Predictor", "Paths", label="uses", arrowhead="vee")
    g.edge("Features", "Weather", label="uses", arrowhead="vee")
    g.edge("Baselines", "Metrics", label="uses", arrowhead="vee")

    # UI hierarchy
    for c in ("OverviewPage", "DataPage", "AnalyticsPage", "ModelPage",
              "ReportsPage", "ArchitecturePage", "ForecastPage"):
        g.edge(c, "Page", arrowhead="empty")
        g.edge("MainWindow", c, label="contains", arrowhead="diamond")
    g.edge("ForecastPage", "Predictor", label="uses", arrowhead="vee")
    g.edge("ModelPage", "Trainer", label="uses", arrowhead="vee")
    g.edge("MainWindow", "Paths", label="uses", arrowhead="vee")

    _save(g, "class_diagram")


def sequence_training() -> None:
    """Sequence diagram for training pipeline (drawn with graphviz)."""
    g = Digraph("seq_train", format="png")
    g.attr(rankdir="TB", fontname=FONT, fontsize="12",
           label="Диаграмма последовательности: обучение модели",
           labelloc="t")
    g.attr("node", shape="box", style="rounded,filled", fillcolor="#dbe9ff",
           fontname=FONT)
    g.attr("edge", fontname=FONT, fontsize="10")

    actors = [
        ("U", "Пользователь"),
        ("S", "train_all.py"),
        ("L", "DataLoader"),
        ("F", "FeatureBuilder"),
        ("Sp", "TimeSeriesSplitter"),
        ("R", "ModelRegistry"),
        ("T", "Trainer"),
        ("B", "BaselineEvaluator"),
        ("FS", "Файловая система"),
    ]
    for nid, lbl in actors:
        g.node(nid, lbl)

    steps = [
        ("U", "S", "1: запуск python -m src.training.train_all"),
        ("S", "L", "2: load_csv()"),
        ("L", "S", "3: DataFrame"),
        ("S", "F", "4: build(df)"),
        ("F", "S", "5: DataFrame с признаками"),
        ("S", "Sp", "6: split() → train/val/test"),
        ("S", "Sp", "7: make_windows(seq_len=168, h=24)"),
        ("S", "B", "8: evaluate(baselines)"),
        ("B", "S", "9: метрики baseline"),
        ("S", "R", "10: build('lstm'|'gru'|'transformer')"),
        ("R", "S", "11: keras.Model"),
        ("S", "T", "12: fit(X_train, y_train, val=...)"),
        ("T", "S", "13: history + scaler"),
        ("T", "FS", "14: save .keras + metadata.pkl"),
        ("S", "T", "15: evaluate(test)"),
        ("T", "S", "16: метрики test"),
        ("S", "FS", "17: training_summary.json + history.png"),
        ("S", "U", "18: сводка результатов"),
    ]
    for src, dst, lbl in steps:
        g.edge(src, dst, label=lbl)

    _save(g, "sequence_training")


def sequence_forecast() -> None:
    g = Digraph("seq_pred", format="png")
    g.attr(rankdir="TB", fontname=FONT, fontsize="12",
           label="Диаграмма последовательности: получение прогноза в GUI",
           labelloc="t")
    g.attr("node", shape="box", style="rounded,filled", fillcolor="#e6f3e6",
           fontname=FONT)
    g.attr("edge", fontname=FONT, fontsize="10")

    actors = [
        ("U", "Пользователь"),
        ("FP", "ForecastPage"),
        ("Pr", "ConsumptionPredictor"),
        ("FS", "Файловая система"),
        ("MD", "Keras-модель"),
        ("M", "Метрики"),
        ("V", "Виджет графика"),
    ]
    for nid, lbl in actors:
        g.node(nid, lbl)

    steps = [
        ("U", "FP", "1: выбрать горизонт (24ч/неделя/год)"),
        ("FP", "Pr", "2: predict_horizon(history)"),
        ("Pr", "FS", "3: load metadata.pkl"),
        ("FS", "Pr", "4: feature_columns, scaler, seq_len, horizon"),
        ("Pr", "FS", "5: load .keras"),
        ("FS", "Pr", "6: keras.Model"),
        ("Pr", "Pr", "7: build_features(history)"),
        ("Pr", "Pr", "8: scaler.transform()"),
        ("Pr", "MD", "9: model.predict(batch[24h блоки])"),
        ("MD", "Pr", "10: y_pred (нормализованный)"),
        ("Pr", "Pr", "11: scaler.inverse_transform()"),
        ("Pr", "M", "12: compute MAE/MAPE/R²"),
        ("M", "Pr", "13: метрики"),
        ("Pr", "FP", "14: DataFrame(timestamp, value)"),
        ("FP", "V", "15: построить график + таблицу"),
        ("V", "U", "16: визуальный отчёт"),
    ]
    for src, dst, lbl in steps:
        g.edge(src, dst, label=lbl)

    _save(g, "sequence_forecast")


def activity_diagram() -> None:
    g = Digraph("activity", format="png")
    g.attr(rankdir="TB", fontname=FONT, fontsize="12",
           label="Диаграмма деятельности: жизненный цикл прогноза",
           labelloc="t")
    g.attr("node", fontname=FONT)
    g.attr("edge", fontname=FONT, fontsize="10")

    g.node("start", "", shape="circle", style="filled", fillcolor="black", width="0.3")
    g.node("end", "", shape="doublecircle", style="filled", fillcolor="black", width="0.3")

    g.node("a1", "Загрузка CSV\nentsoe_timeseries", shape="box", style="rounded,filled",
           fillcolor="#fff2cc")
    g.node("a2", "Очистка пропусков\nи дубликатов", shape="box", style="rounded,filled",
           fillcolor="#fff2cc")
    g.node("d1", "Использовать\nпогоду?", shape="diamond", style="filled", fillcolor="#dae8fc")
    g.node("a3a", "Запрос Open-Meteo,\nприсоединение по часу", shape="box",
           style="rounded,filled", fillcolor="#fff2cc")
    g.node("a3b", "Без погоды", shape="box", style="rounded,filled", fillcolor="#fff2cc")
    g.node("a4", "Календарь и праздники\n(holidays.DE)", shape="box",
           style="rounded,filled", fillcolor="#fff2cc")
    g.node("a5", "Train/Val/Test split\n70/15/15 хронологически", shape="box",
           style="rounded,filled", fillcolor="#fff2cc")
    g.node("a6", "Скользящие окна\nseq_len=168, h=24", shape="box",
           style="rounded,filled", fillcolor="#fff2cc")
    g.node("a7", "Обучение LSTM,\nGRU, Transformer", shape="box",
           style="rounded,filled", fillcolor="#fff2cc")
    g.node("a8", "Базовые модели\n(naive, seasonal, MA)", shape="box",
           style="rounded,filled", fillcolor="#fff2cc")
    g.node("a9", "Оценка на тесте\n(MAE/RMSE/MAPE/R²)", shape="box",
           style="rounded,filled", fillcolor="#fff2cc")
    g.node("d2", "Метрики\nприемлемы?", shape="diamond", style="filled", fillcolor="#dae8fc")
    g.node("a10", "Сохранение\n.keras + .pkl", shape="box", style="rounded,filled",
           fillcolor="#fff2cc")
    g.node("a11", "Прогноз 24ч/неделя/год\nв GUI", shape="box", style="rounded,filled",
           fillcolor="#d5e8d4")
    g.node("a12", "Корректировка\nгиперпараметров", shape="box", style="rounded,filled",
           fillcolor="#f8cecc")

    g.edge("start", "a1")
    g.edge("a1", "a2")
    g.edge("a2", "d1")
    g.edge("d1", "a3a", label="да")
    g.edge("d1", "a3b", label="нет")
    g.edge("a3a", "a4")
    g.edge("a3b", "a4")
    g.edge("a4", "a5")
    g.edge("a5", "a6")
    g.edge("a6", "a7")
    g.edge("a6", "a8")
    g.edge("a7", "a9")
    g.edge("a8", "a9")
    g.edge("a9", "d2")
    g.edge("d2", "a10", label="да")
    g.edge("d2", "a12", label="нет")
    g.edge("a12", "a7")
    g.edge("a10", "a11")
    g.edge("a11", "end")

    _save(g, "activity_diagram")


def architecture_diagram() -> None:
    g = Digraph("architecture", format="png")
    g.attr(rankdir="TB", fontname=FONT, fontsize="12",
           label="Архитектура системы (компонентно-слоевая)", labelloc="t")
    g.attr("node", fontname=FONT)
    g.attr("edge", fontname=FONT, fontsize="10")

    with g.subgraph(name="cluster_ext") as s:
        s.attr(label="Внешние источники", style="dashed", fontname=FONT)
        s.node("entsoe", "ENTSO-E\n(почасовая\nфактическая нагрузка)",
               shape="cylinder", style="filled", fillcolor="#e1d5e7")
        s.node("meteo", "Open-Meteo\n(температура,\nветер, осадки)",
               shape="cylinder", style="filled", fillcolor="#e1d5e7")
        s.node("hol", "python-holidays\n(праздники DE)",
               shape="component", style="filled", fillcolor="#e1d5e7")

    with g.subgraph(name="cluster_data") as s:
        s.attr(label="Слой данных (src/data)", style="rounded,filled",
               fillcolor="#fff2cc", fontname=FONT)
        s.node("loader", "DataLoader\n(loader.py)", shape="box", style="rounded,filled",
               fillcolor="#ffe6cc")
        s.node("features", "FeatureBuilder\n(features.py)", shape="box",
               style="rounded,filled", fillcolor="#ffe6cc")
        s.node("weather", "WeatherProvider\n(weather.py)", shape="box",
               style="rounded,filled", fillcolor="#ffe6cc")

    with g.subgraph(name="cluster_models") as s:
        s.attr(label="Слой моделей (src/models, src/training)",
               style="rounded,filled", fillcolor="#dae8fc", fontname=FONT)
        s.node("lstm", "LSTM", shape="box", style="rounded,filled", fillcolor="#9ec5fe")
        s.node("gru", "GRU", shape="box", style="rounded,filled", fillcolor="#9ec5fe")
        s.node("trans", "Transformer", shape="box", style="rounded,filled",
               fillcolor="#9ec5fe")
        s.node("base", "Baselines", shape="box", style="rounded,filled",
               fillcolor="#9ec5fe")
        s.node("trainer", "Trainer\n(trainer.py)", shape="box", style="rounded,filled",
               fillcolor="#9ec5fe")
        s.node("splits", "TimeSeriesSplitter\n(splits.py)", shape="box",
               style="rounded,filled", fillcolor="#9ec5fe")

    with g.subgraph(name="cluster_inf") as s:
        s.attr(label="Слой прогнозирования (src/forecasting)",
               style="rounded,filled", fillcolor="#d5e8d4", fontname=FONT)
        s.node("predictor", "ConsumptionPredictor\n(predictor.py)",
               shape="box", style="rounded,filled", fillcolor="#a4d39c")
        s.node("metrics", "Metrics\n(metrics.py)", shape="box",
               style="rounded,filled", fillcolor="#a4d39c")

    with g.subgraph(name="cluster_ui") as s:
        s.attr(label="Слой пользовательского интерфейса (src/ui)",
               style="rounded,filled", fillcolor="#f8cecc", fontname=FONT)
        s.node("app", "app.py", shape="box", style="rounded,filled", fillcolor="#f5b7b1")
        s.node("main", "MainWindow", shape="box", style="rounded,filled",
               fillcolor="#f5b7b1")
        s.node("p1", "Overview", shape="box", style="rounded,filled", fillcolor="#f5b7b1")
        s.node("p2", "Data", shape="box", style="rounded,filled", fillcolor="#f5b7b1")
        s.node("p3", "Analytics", shape="box", style="rounded,filled", fillcolor="#f5b7b1")
        s.node("p4", "Forecast", shape="box", style="rounded,filled", fillcolor="#f5b7b1")
        s.node("p5", "Model", shape="box", style="rounded,filled", fillcolor="#f5b7b1")
        s.node("p6", "Reports", shape="box", style="rounded,filled", fillcolor="#f5b7b1")
        s.node("p7", "Architecture", shape="box", style="rounded,filled",
               fillcolor="#f5b7b1")

    with g.subgraph(name="cluster_art") as s:
        s.attr(label="Артефакты (artifacts/)", style="dashed", fontname=FONT)
        s.node("art_m", "*.keras\nmodels/", shape="folder", style="filled",
               fillcolor="#fff2cc")
        s.node("art_p", "metadata.pkl\nmodels/", shape="folder", style="filled",
               fillcolor="#fff2cc")
        s.node("art_r", "*.png + .json\nreports/", shape="folder", style="filled",
               fillcolor="#fff2cc")

    g.edge("entsoe", "loader")
    g.edge("meteo", "weather")
    g.edge("hol", "features")
    g.edge("loader", "features")
    g.edge("weather", "features")
    g.edge("features", "splits")
    g.edge("splits", "trainer")
    g.edge("trainer", "lstm")
    g.edge("trainer", "gru")
    g.edge("trainer", "trans")
    g.edge("trainer", "base")
    g.edge("trainer", "art_m")
    g.edge("trainer", "art_p")
    g.edge("trainer", "art_r")
    g.edge("art_m", "predictor")
    g.edge("art_p", "predictor")
    g.edge("predictor", "metrics")
    g.edge("app", "main")
    g.edge("main", "p1")
    g.edge("main", "p2")
    g.edge("main", "p3")
    g.edge("main", "p4")
    g.edge("main", "p5")
    g.edge("main", "p6")
    g.edge("main", "p7")
    g.edge("p4", "predictor")
    g.edge("p5", "trainer")
    g.edge("p6", "art_r")
    g.edge("p2", "loader")
    g.edge("p3", "features")
    g.edge("p7", "main", style="dashed")

    _save(g, "architecture")


def component_diagram() -> None:
    g = Digraph("component", format="png")
    g.attr(rankdir="LR", fontname=FONT, fontsize="12",
           label="Диаграмма компонентов", labelloc="t")
    g.attr("node", fontname=FONT)

    g.node("ui", "<<component>>\nUI (PySide6)", shape="component",
           style="filled", fillcolor="#f8cecc")
    g.node("forecast", "<<component>>\nForecasting", shape="component",
           style="filled", fillcolor="#d5e8d4")
    g.node("models", "<<component>>\nModels & Training", shape="component",
           style="filled", fillcolor="#dae8fc")
    g.node("data", "<<component>>\nData & Features", shape="component",
           style="filled", fillcolor="#fff2cc")
    g.node("ext", "<<component>>\nExternal APIs\n(ENTSO-E, Open-Meteo)",
           shape="component", style="filled", fillcolor="#e1d5e7")
    g.node("art", "<<artifact>>\nArtifacts (.keras, .pkl, .png)",
           shape="folder", style="filled", fillcolor="#fff2cc")

    g.edge("ui", "forecast", label="API: predict_*()")
    g.edge("ui", "data", label="API: load_csv()")
    g.edge("ui", "models", label="API: train()")
    g.edge("forecast", "art", label="reads")
    g.edge("models", "art", label="writes")
    g.edge("models", "data", label="API: features")
    g.edge("data", "ext", label="HTTP / CSV")

    _save(g, "component_diagram")


def deployment_diagram() -> None:
    g = Digraph("deployment", format="png")
    g.attr(rankdir="TB", fontname=FONT, fontsize="12",
           label="Диаграмма развёртывания", labelloc="t")
    g.attr("node", fontname=FONT)

    with g.subgraph(name="cluster_pc") as s:
        s.attr(label="Рабочая станция пользователя\n(Windows / Linux / macOS)",
               style="rounded,filled", fillcolor="#fff2cc", fontname=FONT)
        s.node("py", "Python 3.10–3.12\nVenv", shape="box3d",
               style="filled", fillcolor="#dae8fc")
        s.node("appn", "energoforecast\n(app.py)", shape="component",
               style="filled", fillcolor="#f8cecc")
        s.node("disk", "Локальный диск\nartifacts/, data/",
               shape="cylinder", style="filled", fillcolor="#e6e6e6")

    g.node("entsoe", "ENTSO-E\n(REST/HTTP)", shape="cloud",
           style="filled", fillcolor="#e1d5e7")
    g.node("meteo", "Open-Meteo\n(REST/HTTP)", shape="cloud",
           style="filled", fillcolor="#e1d5e7")

    g.edge("py", "appn")
    g.edge("appn", "disk", label="чтение/запись\nartifacts")
    g.edge("appn", "entsoe", label="HTTPS")
    g.edge("appn", "meteo", label="HTTPS")

    _save(g, "deployment_diagram")


def data_model_diagram() -> None:
    g = Digraph("data_model", format="png", node_attr={"shape": "record",
                                                        "fontname": FONT})
    g.attr(rankdir="LR", fontname=FONT, fontsize="12",
           label="Модель хранения данных и артефактов модели", labelloc="t")
    g.attr("edge", fontname=FONT, fontsize="9")

    g.node("ts",
           "{Time-series CSV|+ datetime: TIMESTAMP (PK)\\l"
           "+ consumption_MW: FLOAT\\l+ region: VARCHAR\\l}")
    g.node("feat",
           "{Признаковая таблица|+ datetime: TIMESTAMP (PK)\\l"
           "+ consumption_MW: FLOAT\\l+ hour_sin/cos: FLOAT\\l"
           "+ dow_sin/cos: FLOAT\\l+ month_sin/cos: FLOAT\\l"
           "+ is_weekend: INT\\l+ is_holiday: INT\\l"
           "+ temperature: FLOAT (опц.)\\l+ wind_speed: FLOAT (опц.)\\l}")
    g.node("model",
           "{Артефакт модели (.keras)|+ архитектура слоёв\\l+ веса\\l"
           "+ оптимизатор\\l}")
    g.node("meta",
           "{metadata.pkl|+ feature_columns: list\\l"
           "+ seq_len: int = 168\\l+ horizon: int = 24\\l"
           "+ scaler: MinMaxScaler\\l+ train_metrics: dict\\l"
           "+ val_metrics: dict\\l+ test_metrics: dict\\l"
           "+ created_at: datetime\\l+ region_tag: str\\l}")
    g.node("rep",
           "{Отчёты artifacts/reports|+ training_history_*.png\\l"
           "+ training_summary_*.json\\l+ comparison.csv\\l}")

    g.edge("ts", "feat", label="трансформация\nfeatures.py")
    g.edge("feat", "model", label="обучение\ntrainer.py")
    g.edge("feat", "meta", label="статистики\nи scaler")
    g.edge("model", "rep", label="метрики\nи графики")
    g.edge("meta", "rep", label="json")

    _save(g, "data_model")


def main() -> None:
    use_case_diagram()
    class_diagram()
    sequence_training()
    sequence_forecast()
    activity_diagram()
    architecture_diagram()
    component_diagram()
    deployment_diagram()
    data_model_diagram()


if __name__ == "__main__":
    main()
