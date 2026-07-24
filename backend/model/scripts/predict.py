"""Prediction script — uses the best-performing model saved by the notebook.


Usage:
    uv run python predict.py                      # demo predictions
    uv run python predict.py 60 10 20.0 80.0 2023/24
        (transparency_score public_participation_score internet_use_pct
         rural_pop_pct fiscal_year)
"""

import json
import sys
from pathlib import Path

import joblib
import pandas as pd

BASE = Path(__file__).resolve().parents[1]  # backend/model/
MODEL_PATH = BASE / "output" / "best_model.joblib"
META_PATH = BASE / "output" / "model_metadata.json"

_model = joblib.load(MODEL_PATH)
_meta = json.loads(META_PATH.read_text())

FEATURES_NUM = _meta["features_numeric"]
DUMMY_COLS = _meta["dummy_columns"]


def predict(
    transparency_score: float,
    public_participation_score: float,
    internet_use_pct: float,
    rural_pop_pct: float,
    fiscal_year: str,
) -> float:
    """Predict a county's development budget absorption rate (%)."""
    row = dict(
        zip(
            FEATURES_NUM,
            [
                transparency_score,
                public_participation_score,
                internet_use_pct,
                rural_pop_pct,
            ],
        )
    )
    # one-hot fiscal year (reference year 2021/22 -> all dummies zero)
    for dummy in DUMMY_COLS:
        row[dummy] = 1.0 if dummy == f"fy_{fiscal_year}" else 0.0
    return float(_model.predict(pd.DataFrame([row]))[0])


if __name__ == "__main__":
    if len(sys.argv) == 6:
        args = [float(a) for a in sys.argv[1:5]] + [sys.argv[5]]
        print(f"Predicted dev absorption: {predict(*args):.1f}%")
    else:
        print(f"Model: {_meta['best_model']} (test R2 = {_meta['test_r2']})")
        print(
            "Remote, low-connectivity county (FY 2023/24): "
            f"{predict(45, 5, 12.0, 90.0, '2023/24'):.1f}%"
        )
        print(
            "Urban, high-connectivity county (FY 2023/24): "
            f"{predict(70, 25, 45.0, 10.0, '2023/24'):.1f}%"
        )
