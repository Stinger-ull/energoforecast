"""Historical weather data via the free Open-Meteo Archive API.

The archive endpoint requires no API key and supports hourly observations
back to 1940 for any latitude/longitude. We use it to enrich the consumption
time series with temperature features.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import pandas as pd


_OPEN_METEO_URL = "https://archive-api.open-meteo.com/v1/archive"


# Approximate population-weighted centroid of Germany (Würzburg area).
DEFAULT_LATITUDE = 51.1657
DEFAULT_LONGITUDE = 10.4515


@dataclass(frozen=True)
class WeatherRequest:
    start_date: str  # "YYYY-MM-DD"
    end_date: str
    latitude: float = DEFAULT_LATITUDE
    longitude: float = DEFAULT_LONGITUDE
    timezone: str = "UTC"


def fetch_open_meteo_hourly(
    req: WeatherRequest,
    *,
    cache_path: Optional[Path] = None,
    timeout: float = 30.0,
) -> pd.DataFrame:
    """Fetch hourly temperature/humidity from Open-Meteo Archive.

    Returns a DataFrame indexed by Datetime with columns:
        - temperature_2m
        - relative_humidity_2m
        - wind_speed_10m

    If `cache_path` is provided and exists, the data is loaded from disk
    instead of issuing a network request.
    """
    if cache_path is not None and Path(cache_path).exists():
        return pd.read_parquet(cache_path) if str(cache_path).endswith(".parquet") else pd.read_csv(
            cache_path, parse_dates=["Datetime"], index_col="Datetime"
        )

    import requests

    params = {
        "latitude": req.latitude,
        "longitude": req.longitude,
        "start_date": req.start_date,
        "end_date": req.end_date,
        "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m",
        "timezone": req.timezone,
    }
    response = requests.get(_OPEN_METEO_URL, params=params, timeout=timeout)
    response.raise_for_status()
    payload = response.json()

    hourly = payload.get("hourly", {})
    times = hourly.get("time", [])
    if not times:
        raise RuntimeError(f"Open-Meteo returned no hourly data: {payload!r}")

    df = pd.DataFrame(
        {
            "Datetime": pd.to_datetime(times),
            "temperature_2m": hourly.get("temperature_2m", []),
            "relative_humidity_2m": hourly.get("relative_humidity_2m", []),
            "wind_speed_10m": hourly.get("wind_speed_10m", []),
        }
    ).set_index("Datetime")

    if cache_path is not None:
        Path(cache_path).parent.mkdir(parents=True, exist_ok=True)
        if str(cache_path).endswith(".parquet"):
            df.to_parquet(cache_path)
        else:
            df.to_csv(cache_path)

    return df


def merge_weather(
    consumption: pd.DataFrame,
    weather: pd.DataFrame,
    *,
    columns: tuple[str, ...] = ("temperature_2m", "relative_humidity_2m", "wind_speed_10m"),
) -> pd.DataFrame:
    """Left-join hourly weather features onto a consumption DataFrame.

    Forward/back-fills any sparse gaps so the resulting frame is dense.
    """
    if not isinstance(consumption.index, pd.DatetimeIndex):
        raise TypeError("consumption must have a DatetimeIndex")
    if not isinstance(weather.index, pd.DatetimeIndex):
        raise TypeError("weather must have a DatetimeIndex")

    keep = [c for c in columns if c in weather.columns]
    if not keep:
        return consumption.copy()

    merged = consumption.join(weather[keep], how="left")
    merged[keep] = merged[keep].interpolate(method="linear").ffill().bfill()
    return merged
