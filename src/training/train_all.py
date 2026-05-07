"""End-to-end training pipeline.

Trains every model architecture in the registry plus baselines and emits a
single comparison JSON + PNG plots. Designed to be invoked either from a
shell or from the UI.

Example::

    python -m src.training.train_all --epochs 30 --models lstm,gru,transformer
"""
from __future__ import annotations

import argparse
import json
import logging
import os
from pathlib import Path
from typing import Iterable, Optional

import pandas as pd

# Suppress some noisy TensorFlow logging early.
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")

from src.core.path import AppPaths
from src.data.loader import load_consumption_csv
from src.training.baselines_eval import evaluate_baselines
from src.training.splits import SplitFractions
from src.training.trainer import (
    TrainingConfig,
    save_model_artifacts,
    train_model,
)


logger = logging.getLogger("train_all")


def _setup_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def _plot_history(history: dict, out_path: Path, title: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(2, 1, figsize=(10, 6))
    if "loss" in history:
        ax[0].plot(history["loss"], label="train")
    if "val_loss" in history:
        ax[0].plot(history["val_loss"], label="val")
    ax[0].set_title(f"{title} — loss (MSE)")
    ax[0].set_xlabel("epoch")
    ax[0].legend()
    ax[0].grid(alpha=0.3)

    if "mae" in history:
        ax[1].plot(history["mae"], label="train")
    if "val_mae" in history:
        ax[1].plot(history["val_mae"], label="val")
    ax[1].set_title(f"{title} — MAE")
    ax[1].set_xlabel("epoch")
    ax[1].legend()
    ax[1].grid(alpha=0.3)

    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=110)
    plt.close(fig)


def _maybe_add_weather(
    df: pd.DataFrame,
    *,
    cache_path: Path,
    fetch: bool,
) -> tuple[pd.DataFrame, list[str]]:
    """Optionally enrich `df` with weather features. Returns (df, extra_cols)."""
    extra_cols: list[str] = []
    if not fetch and not cache_path.exists():
        return df, extra_cols

    from src.data.weather import (
        WeatherRequest,
        fetch_open_meteo_hourly,
        merge_weather,
    )

    start = df.index.min().strftime("%Y-%m-%d")
    end = df.index.max().strftime("%Y-%m-%d")
    try:
        weather = fetch_open_meteo_hourly(
            WeatherRequest(start_date=start, end_date=end),
            cache_path=cache_path,
        )
    except Exception as exc:
        logger.warning("Weather fetch failed (%s); proceeding without weather features", exc)
        return df, extra_cols

    enriched = merge_weather(df, weather)
    extra_cols = [c for c in ("temperature_2m", "relative_humidity_2m", "wind_speed_10m") if c in enriched.columns]
    return enriched, extra_cols


def run_pipeline(
    *,
    csv_path: Optional[Path] = None,
    models: Iterable[str] = ("lstm", "gru", "transformer"),
    epochs: int = 30,
    batch_size: int = 64,
    seq_len: int = 168,
    horizon: int = 24,
    use_calendar: bool = True,
    use_weather: bool = False,
    region_tag: str = "DE",
    paths: Optional[AppPaths] = None,
) -> dict:
    """Execute the full pipeline and return the consolidated results dict."""
    _setup_logging()
    paths = paths or AppPaths.make()
    csv_path = Path(csv_path) if csv_path else paths.processed_data_dir / "entsoe_timeseries_2025_hourly.csv"

    logger.info("Loading data from %s", csv_path)
    df = load_consumption_csv(csv_path)
    logger.info("Loaded %s rows from %s to %s", len(df), df.index.min(), df.index.max())

    weather_cache = paths.data_dir / "cache" / f"weather_{region_tag}.csv"
    extra_cols: list[str] = []
    if use_weather:
        df, extra_cols = _maybe_add_weather(df, cache_path=weather_cache, fetch=True)
        if extra_cols:
            logger.info("Weather features added: %s", extra_cols)

    splits = SplitFractions()
    summary: dict = {
        "csv_path": str(csv_path),
        "n_rows": int(len(df)),
        "date_min": df.index.min().isoformat(),
        "date_max": df.index.max().isoformat(),
        "seq_len": seq_len,
        "horizon": horizon,
        "splits": {"train": splits.train, "val": splits.val, "test": splits.test},
        "use_calendar": use_calendar,
        "use_weather": bool(extra_cols),
        "extra_cols": extra_cols,
        "models": [],
        "baselines": [],
    }

    logger.info("Evaluating baselines…")
    baselines = evaluate_baselines(
        df,
        seq_len=seq_len,
        horizon=horizon,
        train_fraction=splits.train,
        val_fraction=splits.val,
    )
    for b in baselines:
        summary["baselines"].append(
            {"name": b.name, "n_windows": b.n_windows, "metrics": b.metrics}
        )
        logger.info("  baseline %-22s %s", b.name, b.metrics)

    for model_name in models:
        logger.info("=== training %s ===", model_name)
        cfg = TrainingConfig(
            model_name=model_name,
            seq_len=seq_len,
            horizon=horizon,
            epochs=epochs,
            batch_size=batch_size,
            use_calendar=use_calendar,
            extra_cols=tuple(extra_cols),
            splits=splits,
        )
        model, fs, ts, result = train_model(df, cfg, verbose=2)

        # Save the model and metadata under canonical filenames.
        suffix = f"{region_tag}" if model_name == "lstm" else f"{model_name}_{region_tag}"
        model_filename = f"lstm_{suffix}.keras" if model_name == "lstm" else f"{model_name}_{region_tag}.keras"
        meta_filename = f"metadata_{suffix}.pkl" if model_name == "lstm" else f"metadata_{model_name}_{region_tag}.pkl"

        model_path, meta_path = save_model_artifacts(
            model, fs, ts, result,
            models_dir=paths.models_dir,
            model_filename=model_filename,
            metadata_filename=meta_filename,
            extra_metadata={"region_tag": region_tag},
        )

        history_png = paths.reports_dir / f"training_history_{model_name}_{region_tag}.png"
        _plot_history(result.history, history_png, title=f"{model_name.upper()} {region_tag}")

        summary["models"].append(
            {
                "name": model_name,
                "model_path": str(model_path),
                "metadata_path": str(meta_path),
                "history_plot": str(history_png),
                "feature_columns": result.feature_columns,
                "n_train_samples": result.n_train_samples,
                "n_val_samples": result.n_val_samples,
                "n_test_samples": result.n_test_samples,
                "train_metrics": result.train_metrics,
                "val_metrics": result.val_metrics,
                "test_metrics": result.test_metrics,
                "history": result.history,
            }
        )
        logger.info("  test metrics: %s", result.test_metrics)

    out_path = paths.reports_dir / f"training_summary_{region_tag}.json"
    out_path.write_text(json.dumps(summary, indent=2, default=str))
    logger.info("Wrote summary to %s", out_path)
    return summary


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Train all forecasting models")
    p.add_argument("--csv", type=Path, default=None, help="Path to consumption CSV")
    p.add_argument(
        "--models",
        type=str,
        default="lstm,gru,transformer",
        help="Comma-separated list of model names to train",
    )
    p.add_argument("--epochs", type=int, default=30)
    p.add_argument("--batch-size", type=int, default=64)
    p.add_argument("--seq-len", type=int, default=168)
    p.add_argument("--horizon", type=int, default=24)
    p.add_argument("--no-calendar", action="store_true", help="Disable calendar/holiday features")
    p.add_argument("--with-weather", action="store_true", help="Fetch and use weather features (open-meteo)")
    p.add_argument("--region-tag", type=str, default="DE")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    run_pipeline(
        csv_path=args.csv,
        models=tuple(m.strip() for m in args.models.split(",") if m.strip()),
        epochs=args.epochs,
        batch_size=args.batch_size,
        seq_len=args.seq_len,
        horizon=args.horizon,
        use_calendar=not args.no_calendar,
        use_weather=args.with_weather,
        region_tag=args.region_tag,
    )


if __name__ == "__main__":
    main()
