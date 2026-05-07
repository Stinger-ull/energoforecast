"""Naive baselines for forecasting comparison.

These models are intentionally simple. They establish the floor that any
neural network must beat to be useful.
"""
from __future__ import annotations

from typing import Protocol

import numpy as np


class BaselineModel(Protocol):
    name: str

    def fit(self, history: np.ndarray) -> "BaselineModel": ...
    def predict(self, history: np.ndarray, horizon: int) -> np.ndarray: ...


class NaiveLast(BaselineModel):
    """Predict the next `horizon` steps as the last observed value repeated."""

    name = "naive_last"

    def fit(self, history: np.ndarray) -> "NaiveLast":
        return self

    def predict(self, history: np.ndarray, horizon: int) -> np.ndarray:
        last = float(np.asarray(history).reshape(-1)[-1])
        return np.full(horizon, last, dtype=np.float32)


class SeasonalNaive(BaselineModel):
    """Predict y[t+k] = y[t+k-period].

    For hourly electricity data, period=24 (daily) and period=168 (weekly)
    are the most useful. Default 168 (weekly) typically dominates.
    """

    def __init__(self, period: int = 168):
        self.period = int(period)
        self.name = f"seasonal_naive_{self.period}h"

    def fit(self, history: np.ndarray) -> "SeasonalNaive":
        return self

    def predict(self, history: np.ndarray, horizon: int) -> np.ndarray:
        h = np.asarray(history).reshape(-1)
        if len(h) < self.period:
            return np.full(horizon, float(h[-1]), dtype=np.float32)
        out = np.empty(horizon, dtype=np.float32)
        for k in range(horizon):
            out[k] = h[-self.period + (k % self.period)]
        return out


class MovingAverage(BaselineModel):
    """Predict the mean of the last `window` observations."""

    def __init__(self, window: int = 24):
        self.window = int(window)
        self.name = f"moving_avg_{self.window}h"

    def fit(self, history: np.ndarray) -> "MovingAverage":
        return self

    def predict(self, history: np.ndarray, horizon: int) -> np.ndarray:
        h = np.asarray(history).reshape(-1)
        window = h[-self.window :] if len(h) >= self.window else h
        return np.full(horizon, float(window.mean()), dtype=np.float32)


class HourOfWeekMean(BaselineModel):
    """Predict by averaging values for each (day-of-week, hour) cell.

    Strong baseline for electricity demand because the load profile is highly
    repeatable across weeks.
    """

    name = "hour_of_week_mean"

    def __init__(self) -> None:
        self._table: np.ndarray | None = None  # shape (7, 24)

    def fit(self, history: np.ndarray, *, dow: np.ndarray, hour: np.ndarray) -> "HourOfWeekMean":
        h = np.asarray(history).reshape(-1)
        table = np.full((7, 24), np.nan, dtype=np.float64)
        counts = np.zeros((7, 24), dtype=np.int64)
        sums = np.zeros((7, 24), dtype=np.float64)
        for value, d, hr in zip(h, dow, hour):
            sums[int(d), int(hr)] += float(value)
            counts[int(d), int(hr)] += 1
        with np.errstate(invalid="ignore"):
            table = np.where(counts > 0, sums / np.maximum(counts, 1), float(h.mean()))
        self._table = table
        return self

    def predict(
        self,
        history: np.ndarray,
        horizon: int,
        *,
        future_dow: np.ndarray,
        future_hour: np.ndarray,
    ) -> np.ndarray:
        if self._table is None:
            raise RuntimeError("HourOfWeekMean must be fit() first")
        out = np.empty(horizon, dtype=np.float32)
        for k in range(horizon):
            out[k] = self._table[int(future_dow[k]), int(future_hour[k])]
        return out
