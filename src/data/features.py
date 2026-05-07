"""Feature engineering helpers for electricity consumption time series."""
from __future__ import annotations

from typing import Iterable, Optional

import numpy as np
import pandas as pd


CYCLIC_FEATURE_COLUMNS = (
    "hour_sin", "hour_cos",
    "dow_sin", "dow_cos",
    "month_sin", "month_cos",
)

CALENDAR_FEATURE_COLUMNS = (
    "is_weekend",
    "is_holiday",
)


def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add cyclic time features (sin/cos) for hour, day-of-week, month.

    Expects a DataFrame with a DatetimeIndex.
    """
    if not isinstance(df.index, pd.DatetimeIndex):
        raise TypeError("DataFrame must have a DatetimeIndex")

    out = df.copy()
    idx = out.index
    out["hour_sin"] = np.sin(2 * np.pi * idx.hour / 24)
    out["hour_cos"] = np.cos(2 * np.pi * idx.hour / 24)
    out["dow_sin"] = np.sin(2 * np.pi * idx.dayofweek / 7)
    out["dow_cos"] = np.cos(2 * np.pi * idx.dayofweek / 7)
    out["month_sin"] = np.sin(2 * np.pi * (idx.month - 1) / 12)
    out["month_cos"] = np.cos(2 * np.pi * (idx.month - 1) / 12)
    return out


def add_calendar_features(df: pd.DataFrame, country: str = "DE") -> pd.DataFrame:
    """Add binary calendar features: weekend flag and country holiday flag.

    Falls back gracefully if the `holidays` package is unavailable.
    """
    if not isinstance(df.index, pd.DatetimeIndex):
        raise TypeError("DataFrame must have a DatetimeIndex")

    out = df.copy()
    out["is_weekend"] = (out.index.dayofweek >= 5).astype(np.float32)

    try:
        import holidays as _holidays

        country_holidays = _holidays.country_holidays(country)
        out["is_holiday"] = np.fromiter(
            (1.0 if d.date() in country_holidays else 0.0 for d in out.index),
            dtype=np.float32,
            count=len(out.index),
        )
    except Exception:
        out["is_holiday"] = 0.0
    return out


def assemble_features(
    df: pd.DataFrame,
    target_col: str = "consumption_MW",
    extra_cols: Optional[Iterable[str]] = None,
    use_calendar: bool = False,
    country: str = "DE",
) -> tuple[pd.DataFrame, list[str]]:
    """Build the full feature matrix and return (df, feature_columns).

    The returned feature column list always starts with the target column to
    keep the layout consistent across training and inference.
    """
    out = add_time_features(df)
    if use_calendar:
        out = add_calendar_features(out, country=country)

    feature_cols: list[str] = [target_col]
    feature_cols += list(CYCLIC_FEATURE_COLUMNS)
    if use_calendar:
        feature_cols += list(CALENDAR_FEATURE_COLUMNS)
    if extra_cols:
        for col in extra_cols:
            if col in out.columns and col not in feature_cols:
                feature_cols.append(col)

    return out, feature_cols
