"""Mapping from model name to factory function."""
from __future__ import annotations

from typing import Any, Callable, Dict

from src.models.lstm import build_lstm_model
from src.models.gru import build_gru_model
from src.models.transformer import build_transformer_model


ModelFactory = Callable[..., Any]


MODEL_REGISTRY: Dict[str, ModelFactory] = {
    "lstm": build_lstm_model,
    "gru": build_gru_model,
    "transformer": build_transformer_model,
}


def build_model(name: str, **kwargs: Any) -> Any:
    """Build a Keras model by name.

    Raises KeyError with the list of supported names for misspellings.
    """
    if name not in MODEL_REGISTRY:
        raise KeyError(
            f"Unknown model '{name}'. Available: {sorted(MODEL_REGISTRY.keys())}"
        )
    return MODEL_REGISTRY[name](**kwargs)
