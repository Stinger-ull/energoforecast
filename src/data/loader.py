"""CSV loading utilities for hourly electricity consumption data."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd


_DATETIME_CANDIDATES: tuple[str, ...] = (
    "Datetime", "DateTime", "datetime", "date", "Date",
    "DateUTC", "MTU", "timestamp", "Timestamp", "time", "Time",
)

_CONSUMPTION_CANDIDATES: tuple[str, ...] = (
    "consumption_MW", "consumption", "load", "Load",
    "value", "Value", "MW", "demand", "Demand",
)


def find_datetime_column(df: pd.DataFrame, candidates: Iterable[str] = _DATETIME_CANDIDATES) -> str:
    for col in candidates:
        if col in df.columns:
            return col
    for col in df.columns:
        name = str(col).lower()
        if any(key in name for key in ("date", "time", "timestamp")):
            return col
    raise ValueError(f"No datetime column found in {list(df.columns)}")


def find_consumption_column(df: pd.DataFrame, candidates: Iterable[str] = _CONSUMPTION_CANDIDATES) -> str:
    for col in candidates:
        if col in df.columns:
            return col
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if len(numeric_cols) == 1:
        return numeric_cols[0]
    raise ValueError(f"No consumption column found in {list(df.columns)}")


def load_consumption_csv(
    path: str | Path,
    *,
    group_col: str | None = None,
    group_value: str | None = None,
    target_col: str = "consumption_MW",
    interpolate: bool = True,
) -> pd.DataFrame:
    """Load a CSV of electricity consumption data and normalize to a clean
    hourly DataFrame with a DatetimeIndex and a single ``consumption_MW`` column.

    Handles a number of common formats (Datetime/consumption_MW, ENTSO-E
    DateUTC/Value/CountryCode, etc.).
    """
    df = pd.read_csv(path)
    if df.empty:
        raise ValueError(f"CSV file {path} is empty")

    if group_col and group_value:
        if group_col not in df.columns:
            raise ValueError(f"Group column '{group_col}' missing from CSV")
        df = df[df[group_col] == group_value].copy()
        if df.empty:
            raise ValueError(f"No rows where {group_col} == {group_value}")

    dt_col = find_datetime_column(df)
    val_col = find_consumption_column(df)

    df = df.rename(columns={dt_col: "Datetime", val_col: target_col})
    df["Datetime"] = pd.to_datetime(df["Datetime"], errors="coerce", utc=False)
    df = df.dropna(subset=["Datetime"])
    df[target_col] = pd.to_numeric(df[target_col], errors="coerce")
    df = df.dropna(subset=[target_col])
    df = df.drop_duplicates(subset="Datetime", keep="first")
    df = df.sort_values("Datetime").set_index("Datetime")

    df = df[[target_col]].asfreq("h")
    if interpolate:
        df[target_col] = df[target_col].interpolate(method="linear")
        df[target_col] = df[target_col].ffill().bfill()

    return df
