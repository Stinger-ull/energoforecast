"""Time-series friendly train/val/test splitting and sequence generation."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class SplitFractions:
    train: float = 0.7
    val: float = 0.15
    test: float = 0.15

    def __post_init__(self) -> None:
        total = self.train + self.val + self.test
        if not 0.99 < total < 1.01:
            raise ValueError(f"Split fractions must sum to 1.0, got {total}")


def chronological_split(
    df: pd.DataFrame,
    fractions: SplitFractions = SplitFractions(),
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Return (train, val, test) DataFrames split chronologically.

    No shuffling — the test set is always the most recent slice. This is the
    only honest way to evaluate time-series models.
    """
    n = len(df)
    n_train = int(n * fractions.train)
    n_val = int(n * fractions.val)
    train = df.iloc[:n_train]
    val = df.iloc[n_train : n_train + n_val]
    test = df.iloc[n_train + n_val :]
    return train, val, test


def build_sequences(
    feature_matrix: np.ndarray,
    target_vector: np.ndarray,
    seq_len: int,
    horizon: int,
) -> Tuple[np.ndarray, np.ndarray]:
    """Slide a window over `feature_matrix` to produce supervised pairs.

    feature_matrix: shape (n_steps, n_features)
    target_vector:  shape (n_steps,) or (n_steps, 1)
    Returns:
        X: shape (n_samples, seq_len, n_features)
        y: shape (n_samples, horizon)
    """
    if feature_matrix.ndim != 2:
        raise ValueError("feature_matrix must be 2D")
    target_vector = np.asarray(target_vector).reshape(-1)
    n = len(feature_matrix)
    if n < seq_len + horizon:
        raise ValueError(
            f"Not enough rows ({n}) for seq_len={seq_len}, horizon={horizon}"
        )

    n_samples = n - seq_len - horizon + 1
    X = np.empty((n_samples, seq_len, feature_matrix.shape[1]), dtype=np.float32)
    y = np.empty((n_samples, horizon), dtype=np.float32)
    for i in range(n_samples):
        X[i] = feature_matrix[i : i + seq_len]
        y[i] = target_vector[i + seq_len : i + seq_len + horizon]
    return X, y
