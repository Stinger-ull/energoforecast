"""Transformer encoder-based forecasting model factory."""
from __future__ import annotations

import tensorflow as tf
from tensorflow.keras import layers
from tensorflow.keras.models import Model


def _transformer_encoder_block(
    inputs: tf.Tensor,
    *,
    head_size: int,
    num_heads: int,
    ff_dim: int,
    dropout: float,
) -> tf.Tensor:
    """A single Transformer encoder block (multi-head attention + FFN)."""
    x = layers.LayerNormalization(epsilon=1e-6)(inputs)
    x = layers.MultiHeadAttention(num_heads=num_heads, key_dim=head_size, dropout=dropout)(x, x)
    x = layers.Dropout(dropout)(x)
    res = x + inputs

    x = layers.LayerNormalization(epsilon=1e-6)(res)
    x = layers.Conv1D(filters=ff_dim, kernel_size=1, activation="relu")(x)
    x = layers.Dropout(dropout)(x)
    x = layers.Conv1D(filters=inputs.shape[-1], kernel_size=1)(x)
    return x + res


def build_transformer_model(
    seq_len: int,
    n_features: int,
    horizon: int,
    *,
    head_size: int = 32,
    num_heads: int = 4,
    ff_dim: int = 64,
    num_blocks: int = 2,
    mlp_units: tuple[int, ...] = (64,),
    dropout: float = 0.2,
    learning_rate: float = 1e-3,
) -> Model:
    """Encoder-only Transformer for multi-step forecasting.

    Lightweight by default so it trains in a reasonable time on CPU. Set
    ``num_blocks`` higher for more capacity if a GPU is available.
    """
    from tensorflow.keras.optimizers import Adam

    inputs = layers.Input(shape=(seq_len, n_features))
    x = inputs
    for _ in range(num_blocks):
        x = _transformer_encoder_block(
            x,
            head_size=head_size,
            num_heads=num_heads,
            ff_dim=ff_dim,
            dropout=dropout,
        )

    x = layers.GlobalAveragePooling1D(data_format="channels_last")(x)
    for units in mlp_units:
        x = layers.Dense(units, activation="relu")(x)
        x = layers.Dropout(dropout)(x)
    outputs = layers.Dense(horizon)(x)

    model = Model(inputs, outputs)
    model.compile(optimizer=Adam(learning_rate=learning_rate), loss="mse", metrics=["mae"])
    return model
