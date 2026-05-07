import joblib
import numpy as np
import pandas as pd
from tensorflow.keras.models import load_model

from src.core.path import AppPaths


class ElectricityPredictor:
    """Улучшенный предиктор — чистый, гибкий и стабильный."""

    def __init__(self, group_value: str = "ALL"):
        self.group_value = group_value
        self.paths = AppPaths.make()

        self.model = None
        self.feature_scaler = None
        self.target_scaler = None
        self.seq_len = 336
        self.feature_cols = None

        self._load_model()

    def _load_model(self):
        # Пытаемся загрузить модель для конкретного региона, потом общую
        model_path = self.paths.models_dir / f"lstm_{self.group_value}.keras"
        meta_path = self.paths.models_dir / f"metadata_{self.group_value}.pkl"

        if not model_path.exists():
            model_path = self.paths.models_dir / "lstm_ALL.keras"
            meta_path = self.paths.models_dir / "metadata_ALL.pkl"

        if not model_path.exists():
            model_path = self.paths.models_dir / "energy_lstm_model.keras"
            meta_path = self.paths.models_dir / "metadata_single.pkl"

        self.model = load_model(model_path)
        metadata = joblib.load(meta_path)

        self.feature_scaler = metadata["feature_scaler"]
        self.target_scaler = metadata["target_scaler"]
        self.seq_len = metadata.get("seq_len", 336)
        self.feature_cols = metadata.get("feature_cols",
            ["consumption_MW", "hour_sin", "hour_cos", "dow_sin", "dow_cos", "month_sin", "month_cos"])

        print(f"✅ Загружена модель: {self.group_value} | seq_len={self.seq_len}")

    def add_time_features(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        idx = df.index
        df["hour_sin"] = np.sin(2 * np.pi * idx.hour / 24)
        df["hour_cos"] = np.cos(2 * np.pi * idx.hour / 24)
        df["dow_sin"] = np.sin(2 * np.pi * idx.dayofweek / 7)
        df["dow_cos"] = np.cos(2 * np.pi * idx.dayofweek / 7)
        df["month_sin"] = np.sin(2 * np.pi * (idx.month - 1) / 12)
        df["month_cos"] = np.cos(2 * np.pi * (idx.month - 1) / 12)
        return df

    def predict(self, df: pd.DataFrame, horizon_hours: int = 168) -> pd.DataFrame:
        """Максимально динамичный прогноз — минимальное сглаживание"""
        history = df[["consumption_MW"]].copy()
        history = self.add_time_features(history)

        cols = getattr(self, 'feature_cols', FEATURE_COLUMNS)
        feature_data = history[cols].copy()

        predictions = []
        current_history = feature_data.copy()

        history_mean = df["consumption_MW"].mean()
        history_std = df["consumption_MW"].std()

        for _ in range(horizon_hours):
            seq = current_history.tail(self.seq_len).values
            seq_scaled = self.feature_scaler.transform(seq)

            pred_scaled = self.model.predict(
                seq_scaled.reshape(1, self.seq_len, len(cols)),
                verbose=0
            )
            pred_value = self.target_scaler.inverse_transform(pred_scaled)[0, 0]

            # Минимальное сглаживание
            pred_value = 0.95 * pred_value + 0.05 * history_mean
            pred_value = np.clip(pred_value, history_mean * 0.7, history_mean * 1.6)

            predictions.append(float(pred_value))

            # Добавляем в историю
            next_ts = current_history.index[-1] + pd.Timedelta(hours=1)
            future_row = {
                "consumption_MW": float(pred_value),
                "hour_sin": np.sin(2 * np.pi * next_ts.hour / 24),
                "hour_cos": np.cos(2 * np.pi * next_ts.hour / 24),
                "dow_sin": np.sin(2 * np.pi * next_ts.dayofweek / 7),
                "dow_cos": np.cos(2 * np.pi * next_ts.dayofweek / 7),
                "month_sin": np.sin(2 * np.pi * (next_ts.month - 1) / 12),
                "month_cos": np.cos(2 * np.pi * (next_ts.month - 1) / 12),
            }
            current_history = pd.concat([current_history, pd.DataFrame([future_row], index=[next_ts])])

        forecast_index = pd.date_range(
            start=df.index[-1] + pd.Timedelta(hours=1),
            periods=horizon_hours,
            freq="h"
        )

        return pd.DataFrame({"forecast_MW": predictions}, index=forecast_index)

    def _create_future_row(self, ts, pred_value):
        return {
            "consumption_MW": float(pred_value),
            "hour_sin": np.sin(2 * np.pi * ts.hour / 24),
            "hour_cos": np.cos(2 * np.pi * ts.hour / 24),
            "dow_sin": np.sin(2 * np.pi * ts.dayofweek / 7),
            "dow_cos": np.cos(2 * np.pi * ts.dayofweek / 7),
            "month_sin": np.sin(2 * np.pi * (ts.month - 1) / 12),
            "month_cos": np.cos(2 * np.pi * (ts.month - 1) / 12),
        }


# Совместимость со старым кодом
def predict_hours_recursive(df, model, scaler, horizon_hours=24, **kwargs):
    predictor = ElectricityPredictor(group_value="ALL")
    return predictor.predict(df, horizon_hours)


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