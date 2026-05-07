import warnings
from pathlib import Path
import argparse

import joblib
import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import MinMaxScaler
from tensorflow.keras.callbacks import EarlyStopping
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.models import Sequential

from src.core.path import AppPaths

warnings.filterwarnings("ignore")
np.random.seed(42)
tf.random.set_seed(42)


class UniversalLSTMTrainer:
    """Чистый универсальный тренер с поддержкой температуры и обработкой дубликатов."""

    def __init__(self, data_file="MHLV_2019_2025_combined.csv", group_col=None, group_value=None,
                 seq_len=336, horizon=24):
        self.data_file = data_file
        self.group_col = group_col
        self.group_value = group_value
        self.seq_len = seq_len
        self.horizon = horizon
        self.paths = AppPaths.make()

    def load_data(self):
        df = pd.read_csv(self.paths.raw_data_dir / self.data_file)

        # Фильтрация по региону
        if self.group_col and self.group_value:
            df = df[df[self.group_col] == self.group_value].copy()

        # Обработка времени + удаление дубликатов
        df['Datetime'] = pd.to_datetime(df['DateUTC'], errors='coerce')
        df = df.dropna(subset=['Datetime'])
        df = df.drop_duplicates(subset=['Datetime'], keep='first')   # ← исправление
        df = df.set_index('Datetime').sort_index()

        df = df[['Value']].rename(columns={'Value': 'consumption_MW'})
        df["consumption_MW"] = pd.to_numeric(df["consumption_MW"], errors="coerce")
        df = df.dropna(subset=["consumption_MW"])

        # Заполнение пропусков по часам
        df = df.asfreq('h')
        df["consumption_MW"] = df["consumption_MW"].interpolate(method="linear")

        df = self._add_features(df)
        return df

    def _add_features(self, df):
        df = df.copy()
        idx = df.index

        df["hour_sin"] = np.sin(2 * np.pi * idx.hour / 24)
        df["hour_cos"] = np.cos(2 * np.pi * idx.hour / 24)
        df["dow_sin"] = np.sin(2 * np.pi * idx.dayofweek / 7)
        df["dow_cos"] = np.cos(2 * np.pi * idx.dayofweek / 7)
        df["month_sin"] = np.sin(2 * np.pi * (idx.month - 1) / 12)
        df["month_cos"] = np.cos(2 * np.pi * (idx.month - 1) / 12)

        # Температура (если есть)
        if 'temperature' in df.columns or 'temp' in df.columns:
            temp_col = 'temperature' if 'temperature' in df.columns else 'temp'
            df['temp'] = df[temp_col]

        return df

    def train(self, epochs=60, batch_size=128):
        df = self.load_data()

        feature_cols = [col for col in df.columns if col != "consumption_MW"]
        X_data = df[feature_cols + ["consumption_MW"]].values.astype(float)
        y_data = df[["consumption_MW"]].values.astype(float)

        feature_scaler = MinMaxScaler()
        target_scaler = MinMaxScaler()
        X_scaled = feature_scaler.fit_transform(X_data)
        y_scaled = target_scaler.fit_transform(y_data)

        # Создание последовательностей
        X, y = [], []
        for i in range(len(X_scaled) - self.seq_len - self.horizon + 1):
            X.append(X_scaled[i:i + self.seq_len])
            y.append(y_scaled[i + self.seq_len:i + self.seq_len + self.horizon].flatten())

        X, y = np.array(X), np.array(y)

        split = int(len(X) * 0.85)
        model = self._build_model(X.shape[2])

        model.fit(X[:split], y[:split],
                  validation_data=(X[split:], y[split:]),
                  epochs=epochs,
                  batch_size=batch_size,
                  shuffle=False,
                  callbacks=[EarlyStopping(patience=12, restore_best_weights=True)])

        # Сохранение
        name = f"lstm_{self.group_value or 'ALL'}".replace(" ", "_")
        model.save(self.paths.models_dir / f"{name}.keras")
        joblib.dump({
            "feature_scaler": feature_scaler,
            "target_scaler": target_scaler,
            "seq_len": self.seq_len,
            "feature_cols": feature_cols
        }, self.paths.models_dir / f"metadata_{self.group_value or 'ALL'}.pkl")

        print(f"✅ Модель успешно обучена: {name} | Строк: {len(df):,}")


    def _build_model(self, n_features):
        model = Sequential([
            LSTM(256, return_sequences=True, input_shape=(self.seq_len, n_features)),
            Dropout(0.25),
            LSTM(128),
            Dropout(0.25),
            Dense(64, activation="relu"),
            Dense(self.horizon)
        ])
        model.compile(optimizer="adam", loss="mse", metrics=["mae"])
        return model


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--group-col", default=None)
    parser.add_argument("--group-value", default=None)
    parser.add_argument("--epochs", type=int, default=60)
    args = parser.parse_args()

    trainer = UniversalLSTMTrainer(group_col=args.group_col, group_value=args.group_value)
    trainer.train(epochs=args.epochs)