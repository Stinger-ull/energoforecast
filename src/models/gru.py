"""GRU-based forecasting model factory."""
from __future__ import annotations

from tensorflow.keras.layers import GRU, Dense, Dropout
from tensorflow.keras.models import Sequential


def build_gru_model(
    seq_len: int,
    n_features: int,
    horizon: int,
    *,
    units1: int = 128,
    units2: int = 64,
    dropout: float = 0.2,
    learning_rate: float = 1e-3,
) -> Sequential:
    """A two-layer GRU regression head producing `horizon` outputs.

    GRU uses ~25% fewer parameters than the equivalent LSTM and trains a
    little faster, which makes it a useful comparison architecture.
    """
    from tensorflow.keras.optimizers import Adam

    model = Sequential(
        [
            GRU(units1, return_sequences=True, input_shape=(seq_len, n_features)),
            Dropout(dropout),
            GRU(units2),
            Dropout(dropout),
            Dense(units2, activation="relu"),
            Dense(horizon),
        ]
    )
    model.compile(optimizer=Adam(learning_rate=learning_rate), loss="mse", metrics=["mae"])
    return model
