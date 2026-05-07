"""Generic trainer for sequence-to-sequence forecasting models.

Handles:
- Honest train/val/test split (no shuffling).
- Scaler fit on TRAIN ONLY (no leakage).
- Sequence creation.
- Model training with early stopping.
- Evaluation on the test set with denormalised metrics.
- Persistence of the trained model and metadata.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

from src.data.features import assemble_features
from src.models.registry import build_model
from src.training.metrics import all_metrics
from src.training.splits import SplitFractions, build_sequences, chronological_split


@dataclass
class TrainingConfig:
    model_name: str = "lstm"
    seq_len: int = 168
    horizon: int = 24
    epochs: int = 30
    batch_size: int = 64
    patience: int = 5
    learning_rate: float = 1e-3
    target_col: str = "consumption_MW"
    use_calendar: bool = True
    extra_cols: Tuple[str, ...] = ()
    splits: SplitFractions = field(default_factory=SplitFractions)
    model_kwargs: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TrainingResult:
    config: TrainingConfig
    history: Dict[str, List[float]]
    test_metrics: Dict[str, float]
    val_metrics: Dict[str, float]
    train_metrics: Dict[str, float]
    feature_columns: List[str]
    n_train_samples: int
    n_val_samples: int
    n_test_samples: int


def _prepare_sequences(
    df: pd.DataFrame,
    feature_cols: List[str],
    target_col: str,
    feature_scaler: MinMaxScaler,
    target_scaler: MinMaxScaler,
    seq_len: int,
    horizon: int,
) -> Tuple[np.ndarray, np.ndarray]:
    if len(df) < seq_len + horizon:
        return (
            np.empty((0, seq_len, len(feature_cols)), dtype=np.float32),
            np.empty((0, horizon), dtype=np.float32),
        )
    feature_matrix = feature_scaler.transform(df[feature_cols].to_numpy(dtype=np.float32))
    target_vector = target_scaler.transform(df[[target_col]].to_numpy(dtype=np.float32)).reshape(-1)
    return build_sequences(feature_matrix, target_vector, seq_len, horizon)


def train_model(
    df: pd.DataFrame,
    config: TrainingConfig,
    *,
    verbose: int = 1,
) -> Tuple[Any, MinMaxScaler, MinMaxScaler, TrainingResult]:
    """Train one model end-to-end and return (model, feature_scaler, target_scaler, result).

    Expects ``df`` to be a DataFrame with a DatetimeIndex and a column named
    ``config.target_col`` (default ``consumption_MW``).
    """
    from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau

    df_with_features, feature_cols = assemble_features(
        df,
        target_col=config.target_col,
        extra_cols=config.extra_cols,
        use_calendar=config.use_calendar,
    )

    train_df, val_df, test_df = chronological_split(df_with_features, config.splits)

    # Fit scalers on TRAIN ONLY — this is the critical no-leakage step.
    feature_scaler = MinMaxScaler()
    target_scaler = MinMaxScaler()
    feature_scaler.fit(train_df[feature_cols].to_numpy(dtype=np.float32))
    target_scaler.fit(train_df[[config.target_col]].to_numpy(dtype=np.float32))

    X_train, y_train = _prepare_sequences(
        train_df, feature_cols, config.target_col,
        feature_scaler, target_scaler, config.seq_len, config.horizon,
    )
    X_val, y_val = _prepare_sequences(
        val_df, feature_cols, config.target_col,
        feature_scaler, target_scaler, config.seq_len, config.horizon,
    )
    X_test, y_test = _prepare_sequences(
        test_df, feature_cols, config.target_col,
        feature_scaler, target_scaler, config.seq_len, config.horizon,
    )

    if len(X_train) == 0:
        raise ValueError("Train split has no full sequences — increase data size or shrink seq_len/horizon")

    model = build_model(
        config.model_name,
        seq_len=config.seq_len,
        n_features=len(feature_cols),
        horizon=config.horizon,
        learning_rate=config.learning_rate,
        **config.model_kwargs,
    )

    callbacks = [
        EarlyStopping(monitor="val_loss", patience=config.patience, restore_best_weights=True),
        ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=max(1, config.patience // 2), min_lr=1e-5),
    ]

    history = model.fit(
        X_train, y_train,
        validation_data=(X_val, y_val) if len(X_val) > 0 else None,
        epochs=config.epochs,
        batch_size=config.batch_size,
        callbacks=callbacks,
        verbose=verbose,
        shuffle=False,
    )

    def _evaluate(X: np.ndarray, y: np.ndarray) -> Dict[str, float]:
        if len(X) == 0:
            return {k: float("nan") for k in ("mae", "rmse", "mape", "smape", "r2")}
        y_pred_scaled = model.predict(X, verbose=0)
        y_pred = target_scaler.inverse_transform(y_pred_scaled.reshape(-1, 1)).reshape(y_pred_scaled.shape)
        y_true = target_scaler.inverse_transform(y.reshape(-1, 1)).reshape(y.shape)
        return all_metrics(y_true, y_pred)

    train_metrics = _evaluate(X_train, y_train)
    val_metrics = _evaluate(X_val, y_val)
    test_metrics = _evaluate(X_test, y_test)

    result = TrainingResult(
        config=config,
        history={k: [float(v) for v in vals] for k, vals in history.history.items()},
        test_metrics=test_metrics,
        val_metrics=val_metrics,
        train_metrics=train_metrics,
        feature_columns=feature_cols,
        n_train_samples=int(len(X_train)),
        n_val_samples=int(len(X_val)),
        n_test_samples=int(len(X_test)),
    )
    return model, feature_scaler, target_scaler, result


def save_model_artifacts(
    model: Any,
    feature_scaler: MinMaxScaler,
    target_scaler: MinMaxScaler,
    result: TrainingResult,
    *,
    models_dir: Path,
    model_filename: str,
    metadata_filename: str,
    extra_metadata: Optional[Dict[str, Any]] = None,
) -> Tuple[Path, Path]:
    """Persist a trained model + metadata pickle in a consistent format."""
    models_dir = Path(models_dir)
    models_dir.mkdir(parents=True, exist_ok=True)

    model_path = models_dir / model_filename
    meta_path = models_dir / metadata_filename

    model.save(model_path)

    metadata: Dict[str, Any] = {
        "model_name": result.config.model_name,
        "feature_scaler": feature_scaler,
        "target_scaler": target_scaler,
        "feature_columns": result.feature_columns,
        # Backwards-compat alias used by older code paths.
        "feature_cols": result.feature_columns,
        "target_col": result.config.target_col,
        "seq_len": result.config.seq_len,
        "horizon": result.config.horizon,
        "use_calendar": result.config.use_calendar,
        "extra_cols": list(result.config.extra_cols),
        "test_metrics": result.test_metrics,
        "val_metrics": result.val_metrics,
        "train_metrics": result.train_metrics,
        "history": result.history,
        "n_train_samples": result.n_train_samples,
        "n_val_samples": result.n_val_samples,
        "n_test_samples": result.n_test_samples,
    }
    if extra_metadata:
        metadata.update(extra_metadata)

    joblib.dump(metadata, meta_path)
    return model_path, meta_path
