"""Inference-time forecaster.

Loads a trained Keras model + metadata and produces multi-step forecasts.
The model emits ``horizon`` steps in one shot; longer horizons are produced
by rolling the window forward in chunks of ``horizon`` (no per-hour Python
loop, and no magic clipping).
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from tensorflow.keras.models import load_model

from src.core.path import AppPaths
from src.data.features import (
    CALENDAR_FEATURE_COLUMNS,
    CYCLIC_FEATURE_COLUMNS,
    add_calendar_features,
    add_time_features,
)


logger = logging.getLogger(__name__)


_DEFAULT_FEATURE_COLUMNS: Tuple[str, ...] = (
    "consumption_MW",
    *CYCLIC_FEATURE_COLUMNS,
)


class ElectricityPredictor:
    """Forecaster wrapping a Keras seq2seq model for hourly electricity load."""

    def __init__(
        self,
        group_value: str = "DE",
        *,
        paths: Optional[AppPaths] = None,
        model_filename: Optional[str] = None,
        metadata_filename: Optional[str] = None,
    ) -> None:
        self.paths = paths or AppPaths.make()
        self.group_value = group_value

        self.model = None
        self.feature_scaler = None
        self.target_scaler = None
        self.seq_len: int = 168
        self.horizon: int = 24
        self.feature_cols: List[str] = list(_DEFAULT_FEATURE_COLUMNS)
        self.use_calendar: bool = False
        self.target_col: str = "consumption_MW"

        self._load_model(model_filename=model_filename, metadata_filename=metadata_filename)

    def _load_model(
        self,
        *,
        model_filename: Optional[str],
        metadata_filename: Optional[str],
    ) -> None:
        models_dir = self.paths.models_dir

        candidates: List[Tuple[Path, Path]] = []
        if model_filename and metadata_filename:
            candidates.append((models_dir / model_filename, models_dir / metadata_filename))

        for stem, meta_stem in (
            (f"lstm_{self.group_value}", f"metadata_{self.group_value}"),
            (f"gru_{self.group_value}", f"metadata_gru_{self.group_value}"),
            (f"transformer_{self.group_value}", f"metadata_transformer_{self.group_value}"),
            ("lstm_ALL", "metadata_ALL"),
            ("energy_lstm_model", "metadata_single"),
        ):
            for ext in (".keras", ".h5"):
                candidates.append((models_dir / f"{stem}{ext}", models_dir / f"{meta_stem}.pkl"))

        chosen: Optional[Tuple[Path, Path]] = next(
            ((m, p) for (m, p) in candidates if m.exists() and p.exists()),
            None,
        )
        if chosen is None:
            raise FileNotFoundError(
                f"No (model, metadata) pair found in {models_dir}. Train a model first via "
                "`python -m src.training.train_all`."
            )

        model_path, meta_path = chosen
        logger.info("Loading model from %s with metadata %s", model_path, meta_path)

        self.model = load_model(model_path)
        metadata = joblib.load(meta_path)

        self.feature_scaler = metadata["feature_scaler"]
        self.target_scaler = metadata["target_scaler"]

        self.seq_len = int(metadata.get("seq_len", self.seq_len))
        self.horizon = int(metadata.get("horizon", self.horizon))

        cols = metadata.get("feature_columns") or metadata.get("feature_cols")
        if cols:
            self.feature_cols = list(cols)
        self.use_calendar = bool(metadata.get("use_calendar", False)) or any(
            c in self.feature_cols for c in CALENDAR_FEATURE_COLUMNS
        )

        self.target_col = str(metadata.get("target_col") or "consumption_MW")
        if self.target_col not in self.feature_cols and "consumption_MW" in self.feature_cols:
            self.target_col = "consumption_MW"

    def _ensure_features(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        if "consumption_MW" not in out.columns:
            raise ValueError("Input DataFrame must have a 'consumption_MW' column")
        out = add_time_features(out)
        if self.use_calendar:
            out = add_calendar_features(out, country=self.group_value)

        missing = [c for c in self.feature_cols if c not in out.columns]
        if missing:
            for col in missing:
                out[col] = 0.0
            logger.warning(
                "Filled missing exogenous columns with zeros (no fresh values "
                "available at inference time): %s",
                missing,
            )
        return out

    def _row_for_timestamp(self, ts: pd.Timestamp, value: float) -> dict:
        row = {
            "consumption_MW": float(value),
            "hour_sin": float(np.sin(2 * np.pi * ts.hour / 24)),
            "hour_cos": float(np.cos(2 * np.pi * ts.hour / 24)),
            "dow_sin": float(np.sin(2 * np.pi * ts.dayofweek / 7)),
            "dow_cos": float(np.cos(2 * np.pi * ts.dayofweek / 7)),
            "month_sin": float(np.sin(2 * np.pi * (ts.month - 1) / 12)),
            "month_cos": float(np.cos(2 * np.pi * (ts.month - 1) / 12)),
        }
        if self.use_calendar:
            row["is_weekend"] = float(1.0 if ts.dayofweek >= 5 else 0.0)
            try:
                import holidays as _holidays

                country_holidays = _holidays.country_holidays(self.group_value)
                row["is_holiday"] = float(1.0 if ts.date() in country_holidays else 0.0)
            except Exception:
                row["is_holiday"] = 0.0

        for col in self.feature_cols:
            row.setdefault(col, 0.0)
        return row

    def predict(self, df: pd.DataFrame, horizon_hours: int = 24) -> pd.DataFrame:
        """Forecast ``horizon_hours`` ahead and return a DataFrame.

        The returned frame has a DatetimeIndex starting one hour after the
        input frame and a single ``forecast_MW`` column.
        """
        if self.model is None:
            raise RuntimeError("Model is not loaded")
        if horizon_hours <= 0:
            raise ValueError("horizon_hours must be positive")

        df = self._ensure_features(df)
        history = df[self.feature_cols].copy()

        all_preds: List[float] = []
        all_timestamps: List[pd.Timestamp] = []
        last_ts = history.index[-1]

        n_features = len(self.feature_cols)
        steps_remaining = int(horizon_hours)

        while steps_remaining > 0:
            seq = history[self.feature_cols].tail(self.seq_len).to_numpy(dtype=np.float32)
            seq_scaled = self.feature_scaler.transform(seq).reshape(1, self.seq_len, n_features)

            pred_scaled = self.model.predict(seq_scaled, verbose=0)
            pred_block_scaled = np.asarray(pred_scaled).reshape(-1, 1)
            pred_block = self.target_scaler.inverse_transform(pred_block_scaled).reshape(-1)

            take = min(self.horizon, steps_remaining)
            future_rows: List[dict] = []
            future_index: List[pd.Timestamp] = []
            for i in range(take):
                ts = last_ts + pd.Timedelta(hours=i + 1)
                value = float(pred_block[i])
                all_preds.append(value)
                all_timestamps.append(ts)
                future_rows.append(self._row_for_timestamp(ts, value))
                future_index.append(ts)

            future_df = pd.DataFrame(future_rows, index=pd.DatetimeIndex(future_index))[self.feature_cols]
            history = pd.concat([history, future_df])
            last_ts = future_index[-1]
            steps_remaining -= take

        return pd.DataFrame(
            {"forecast_MW": all_preds},
            index=pd.DatetimeIndex(all_timestamps, name="Datetime"),
        )


def predict_hours_recursive(
    df: pd.DataFrame,
    *_args,
    horizon_hours: int = 24,
    group_value: str = "DE",
    **_kwargs,
) -> pd.DataFrame:
    """Backwards-compat shim used by older UI/forecasting code."""
    predictor = ElectricityPredictor(group_value=group_value)
    return predictor.predict(df, horizon_hours=horizon_hours)


def aggregate_forecast(series: pd.Series, mode: str = "Часы") -> pd.Series:
    if mode == "Часы":
        return series
    if mode == "Дни":
        return series.resample("D").mean()
    if mode == "Недели":
        return series.resample("W").mean()
    if mode == "Месяцы":
        return series.resample("ME").mean()
    if mode == "Годы":
        return series.resample("YE").mean()
    return series
