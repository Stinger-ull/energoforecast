"""Data preparation utility.

Two modes:

1. ``synthetic``: build a plausible hourly electricity consumption series for
   testing/demo. Useful when the real CSV is missing or too large to ship.
2. ``weather``: download Open-Meteo Archive weather for Germany covering the
   same period as the consumption CSV and cache it under ``data/cache/``.

Examples::

    python -m tools.generate_data synthetic --days 365
    python -m tools.generate_data weather --region DE
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.core.path import AppPaths


logger = logging.getLogger("generate_data")


def _setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def generate_synthetic_consumption(
    *,
    start: str = "2024-01-01",
    days: int = 365,
    base_load_mw: float = 55_000.0,
    seed: int = 42,
) -> pd.DataFrame:
    """Build a synthetic hourly consumption series with realistic seasonality.

    The signal is a sum of:
    - daily cycle (peaks ~08-10 and ~18-20)
    - weekly cycle (weekend dip)
    - yearly cycle (winter peak)
    - small white noise
    """
    rng = np.random.default_rng(seed)
    n = days * 24
    idx = pd.date_range(start=start, periods=n, freq="h")

    hour = idx.hour.to_numpy()
    dow = idx.dayofweek.to_numpy()
    doy = idx.dayofyear.to_numpy()

    daily = (
        np.sin(2 * np.pi * (hour - 6) / 24) * 6000.0
        + np.sin(2 * np.pi * (hour - 18) / 24) * 4000.0
    )
    weekly = -np.where(dow >= 5, 5000.0, 0.0)
    yearly = np.cos(2 * np.pi * (doy - 15) / 365.0) * 8000.0  # winter peak
    noise = rng.normal(0.0, 1500.0, size=n)

    consumption = base_load_mw + daily + weekly + yearly + noise
    consumption = np.clip(consumption, base_load_mw * 0.4, base_load_mw * 1.8)

    return pd.DataFrame({"Datetime": idx, "consumption_MW": consumption}).set_index(
        "Datetime"
    )


def cmd_synthetic(args: argparse.Namespace) -> int:
    paths = AppPaths.make()
    out = Path(args.output) if args.output else paths.processed_data_dir / "synthetic_hourly.csv"
    df = generate_synthetic_consumption(start=args.start, days=args.days, seed=args.seed)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.reset_index().to_csv(out, index=False)
    logger.info("Wrote %s rows to %s (%s — %s)", len(df), out, df.index.min(), df.index.max())
    return 0


def cmd_weather(args: argparse.Namespace) -> int:
    paths = AppPaths.make()
    csv_path = (
        Path(args.consumption_csv)
        if args.consumption_csv
        else paths.processed_data_dir / "entsoe_timeseries_2025_hourly.csv"
    )
    if not csv_path.exists():
        logger.error("Consumption CSV not found: %s", csv_path)
        return 1

    from src.data.loader import load_consumption_csv
    from src.data.weather import (
        DEFAULT_LATITUDE,
        DEFAULT_LONGITUDE,
        WeatherRequest,
        fetch_open_meteo_hourly,
    )

    df = load_consumption_csv(csv_path)
    start = df.index.min().strftime("%Y-%m-%d")
    end = df.index.max().strftime("%Y-%m-%d")

    cache = paths.data_dir / "cache" / f"weather_{args.region}.csv"
    logger.info(
        "Fetching Open-Meteo archive for %s..%s near (%s, %s) -> %s",
        start, end, DEFAULT_LATITUDE, DEFAULT_LONGITUDE, cache,
    )
    weather = fetch_open_meteo_hourly(
        WeatherRequest(start_date=start, end_date=end),
        cache_path=cache,
    )
    logger.info("Got %s rows of weather. Saved to %s", len(weather), cache)
    return 0


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Data preparation utilities")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_synth = sub.add_parser("synthetic", help="Generate a synthetic hourly consumption CSV")
    p_synth.add_argument("--start", type=str, default="2024-01-01")
    p_synth.add_argument("--days", type=int, default=365)
    p_synth.add_argument("--seed", type=int, default=42)
    p_synth.add_argument("--output", type=str, default=None)
    p_synth.set_defaults(func=cmd_synthetic)

    p_weather = sub.add_parser("weather", help="Download Open-Meteo weather for the consumption period")
    p_weather.add_argument("--region", type=str, default="DE")
    p_weather.add_argument("--consumption-csv", type=str, default=None)
    p_weather.set_defaults(func=cmd_weather)

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    _setup_logging()
    args = _parse_args(argv)
    return int(args.func(args) or 0)


if __name__ == "__main__":
    sys.exit(main())
