"""Forecast quality metrics."""
from __future__ import annotations

from typing import Dict

import numpy as np


def _flatten(a: np.ndarray) -> np.ndarray:
    return np.asarray(a).reshape(-1)


def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean(np.abs(_flatten(y_true) - _flatten(y_pred))))


def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    diff = _flatten(y_true) - _flatten(y_pred)
    return float(np.sqrt(np.mean(diff * diff)))


def mape(y_true: np.ndarray, y_pred: np.ndarray, eps: float = 1e-6) -> float:
    yt = _flatten(y_true)
    yp = _flatten(y_pred)
    denom = np.maximum(np.abs(yt), eps)
    return float(np.mean(np.abs(yt - yp) / denom) * 100.0)


def smape(y_true: np.ndarray, y_pred: np.ndarray, eps: float = 1e-6) -> float:
    yt = _flatten(y_true)
    yp = _flatten(y_pred)
    denom = np.maximum((np.abs(yt) + np.abs(yp)) / 2.0, eps)
    return float(np.mean(np.abs(yt - yp) / denom) * 100.0)


def r2(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    yt = _flatten(y_true)
    yp = _flatten(y_pred)
    ss_res = float(np.sum((yt - yp) ** 2))
    ss_tot = float(np.sum((yt - yt.mean()) ** 2))
    if ss_tot == 0.0:
        return float("nan")
    return 1.0 - ss_res / ss_tot


def all_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    return {
        "mae": mae(y_true, y_pred),
        "rmse": rmse(y_true, y_pred),
        "mape": mape(y_true, y_pred),
        "smape": smape(y_true, y_pred),
        "r2": r2(y_true, y_pred),
    }
