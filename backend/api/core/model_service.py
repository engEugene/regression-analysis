"""
Loads the saved best model and serves predictions.

Mirrors the logic of model/scripts/predict.py,
kept separate so the API is self-contained and can hot-reload the model after
a retrain without restarting the server.
"""

import json

import joblib
import pandas as pd

from api.core.config import METADATA_PATH, MODEL_PATH

_state: dict = {}


def _load() -> None:
    _state["model"] = joblib.load(MODEL_PATH)
    _state["meta"] = json.loads(METADATA_PATH.read_text())


def reload_model() -> None:
    """Re-read the model from disk (called after a retrain)."""
    _load()


def get_meta() -> dict:
    if not _state:
        _load()
    return _state["meta"]


def predict(payload) -> float:
    """Run one prediction from a validated PredictionRequest."""
    if not _state:
        _load()
    meta = _state["meta"]
    row = {
        "transparency_score": payload.transparency_score,
        "public_participation_score": payload.public_participation_score,
        "internet_use_pct": payload.internet_use_pct,
        "rural_pop_pct": payload.rural_pop_pct,
    }
    # one-hot fiscal year (reference year -> all dummies zero)
    for dummy in meta["dummy_columns"]:
        row[dummy] = 1.0 if dummy == f"fy_{payload.fiscal_year}" else 0.0
    X = pd.DataFrame([row])[meta["features_numeric"] + meta["dummy_columns"]]
    return float(_state["model"].predict(X)[0])
