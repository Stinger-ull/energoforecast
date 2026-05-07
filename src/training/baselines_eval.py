"""Evaluate baseline forecasters on the test split.

The baselines emit forecasts in chunks of `horizon` hours so they are
directly comparable to the neural-network models evaluated by `trainer.py`.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

import numpy as np
import pandas as pd

from src.models.baselines import (
    BaselineModel,
    HourOfWeekMean,
    MovingAverage,
    NaiveLast,
    SeasonalNaive,
)
from src.training.metrics import all_metrics


@dataclass(frozen=True)
class BaselineEvalResult:
    name: str
    metrics: Dict[str, float]
    n_windows: int


def _rolling_baseline_eval(
    name: str,
    history_full: np.ndarray,
    timestamps: pd.DatetimeIndex,
    test_start_idx: int,
    seq_len: int,
    horizon: int,
    *,
    fit_fn,
    predict_fn,
) -> BaselineEvalResult:
    preds: List[np.ndarray] = []
    truths: List[np.ndarray] = []

    n_total = len(history_full)
    i = test_start_idx
    while i + horizon <= n_total:
        history = history_full[max(0, i - seq_len) : i]
        future = history_full[i : i + horizon]
        future_idx = timestamps[i : i + horizon]

        model = fit_fn(history)
        pred = predict_fn(model, history, future_idx)
        preds.append(np.asarray(pred, dtype=np.float32))
        truths.append(np.asarray(future, dtype=np.float32))
        i += horizon

    if not preds:
        return BaselineEvalResult(name=name, metrics={}, n_windows=0)

    y_pred = np.concatenate(preds)
    y_true = np.concatenate(truths)
    return BaselineEvalResult(name=name, metrics=all_metrics(y_true, y_pred), n_windows=len(preds))


def evaluate_baselines(
    df: pd.DataFrame,
    *,
    target_col: str = "consumption_MW",
    seq_len: int = 168,
    horizon: int = 24,
    train_fraction: float = 0.7,
    val_fraction: float = 0.15,
) -> List[BaselineEvalResult]:
    """Run all baselines on the test slice of `df` and return their metrics."""
    series = df[target_col].to_numpy(dtype=np.float32)
    n = len(series)
    test_start = int(n * (train_fraction + val_fraction))

    timestamps = df.index
    dow = timestamps.dayofweek.to_numpy()
    hour = timestamps.hour.to_numpy()

    train_history = series[:test_start]
    train_dow = dow[:test_start]
    train_hour = hour[:test_start]

    results: List[BaselineEvalResult] = []

    def fit_naive(h):
        return NaiveLast().fit(h)

    def predict_naive(model: BaselineModel, h, _idx):
        return model.predict(h, horizon)

    results.append(
        _rolling_baseline_eval(
            "naive_last", series, timestamps, test_start, seq_len, horizon,
            fit_fn=fit_naive, predict_fn=predict_naive,
        )
    )

    for period in (24, 168):
        def _fit(h, period=period):
            return SeasonalNaive(period=period).fit(h)

        def _predict(model, h, _idx):
            return model.predict(h, horizon)

        results.append(
            _rolling_baseline_eval(
                f"seasonal_naive_{period}h", series, timestamps, test_start, seq_len, horizon,
                fit_fn=_fit, predict_fn=_predict,
            )
        )

    def fit_ma(h):
        return MovingAverage(window=24).fit(h)

    def predict_ma(model, h, _idx):
        return model.predict(h, horizon)

    results.append(
        _rolling_baseline_eval(
            "moving_avg_24h", series, timestamps, test_start, seq_len, horizon,
            fit_fn=fit_ma, predict_fn=predict_ma,
        )
    )

    # Hour-of-week baseline needs (dow, hour) at fit time; fit ONCE on train.
    how = HourOfWeekMean().fit(train_history, dow=train_dow, hour=train_hour)
    preds: List[np.ndarray] = []
    truths: List[np.ndarray] = []
    i = test_start
    while i + horizon <= n:
        future_dow = dow[i : i + horizon]
        future_hour = hour[i : i + horizon]
        pred = how.predict(
            history=series[max(0, i - seq_len) : i],
            horizon=horizon,
            future_dow=future_dow,
            future_hour=future_hour,
        )
        preds.append(pred.astype(np.float32))
        truths.append(series[i : i + horizon].astype(np.float32))
        i += horizon
    if preds:
        results.append(
            BaselineEvalResult(
                name="hour_of_week_mean",
                metrics=all_metrics(np.concatenate(truths), np.concatenate(preds)),
                n_windows=len(preds),
            )
        )

    return results
