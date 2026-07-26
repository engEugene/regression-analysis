"""Model retraining — triggered when new data is streamed or uploaded.

Flow: validate new rows -> append to the existing panel dataset (deduped on
county + fiscal_year) -> refit the same pipeline architecture (StandardScaler +
Ridge, the best-performing model from Task 1) on existing + new data -> evaluate
on a held-out split -> back up the previous model and save the new one -> the
prediction service hot-reloads it.
"""

import json
import os
import shutil
from datetime import datetime, timezone

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import Ridge
from sklearn.metrics import r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from api.core import model_service
from api.core.config import DATA_PATH, METADATA_PATH, MODEL_PATH
from api.schemas.prediction import CountyRecord

RANDOM_STATE = 42


class RetrainUnavailableError(RuntimeError):
    """Retraining needs a writable filesystem (not available on serverless)."""


def retrain(records: list[CountyRecord]) -> dict:
    # Serverless deployments (e.g. Vercel) mount the code read-only, so the
    # updated dataset/model could never be persisted — fail fast with a clear
    # message instead of an OSError halfway through.
    if not os.access(DATA_PATH.parent, os.W_OK):
        raise RetrainUnavailableError(
            "Retraining is disabled on this deployment: the serverless "
            "filesystem is read-only. Run the API locally to retrain."
        )

    meta = model_service.get_meta()
    features_num = meta["features_numeric"]
    target = meta["target"]

    # 1. merge new data into the existing panel (keep the newest row per county-year)
    new_rows = pd.DataFrame([r.model_dump() for r in records])
    panel = pd.read_csv(DATA_PATH)
    panel = (
        pd.concat([panel, new_rows], ignore_index=True)
        .drop_duplicates(subset=["county", "fiscal_year"], keep="last")
        .sort_values(["county", "fiscal_year"])
        .reset_index(drop=True)
    )

    # 2. rebuild the feature matrix exactly as in Task 1
    X = pd.concat(
        [
            panel[features_num],
            pd.get_dummies(panel["fiscal_year"], prefix="fy",
                           drop_first=True, dtype=float),
        ],
        axis=1,
    )
    # keep dummy columns aligned with what the model expects
    for dummy in meta["dummy_columns"]:
        if dummy not in X.columns:
            X[dummy] = 0.0
    X = X[features_num + meta["dummy_columns"]]
    y = panel[target]

    # 3. refit the best-performing architecture (StandardScaler + Ridge)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE
    )
    pipe = Pipeline(
        [
            ("pre", ColumnTransformer(
                [("scale", StandardScaler(), features_num)],
                remainder="passthrough")),
            ("model", Ridge(alpha=1.0)),
        ]
    )
    pipe.fit(X_train, y_train)
    pred = pipe.predict(X_test)
    new_r2 = float(r2_score(y_test, pred))
    new_rmse = float(root_mean_squared_error(y_test, pred))

    # 4. persist: dataset, model (previous one backed up), metadata
    panel.to_csv(DATA_PATH, index=False)
    previous_r2 = meta.get("test_r2")
    shutil.copy(MODEL_PATH, MODEL_PATH.with_suffix(".prev.joblib"))
    joblib.dump(pipe, MODEL_PATH)

    meta.update(
        best_model="Ridge (retrained via API)",
        test_r2=round(new_r2, 4),
        test_rmse=round(new_rmse, 4),
        trained_on=f"{DATA_PATH.name} ({len(panel)} rows, retrained "
                   f"{datetime.now(timezone.utc).isoformat(timespec='seconds')})",
    )
    METADATA_PATH.write_text(json.dumps(meta, indent=2))

    # 5. hot-reload so /predict uses the new model immediately
    model_service.reload_model()

    return {
        "status": "retrained",
        "rows_received": len(new_rows),
        "rows_in_training_data": len(panel),
        "previous_test_r2": previous_r2,
        "new_test_r2": round(new_r2, 4),
        "new_test_rmse": round(new_rmse, 4),
        "model_saved": str(MODEL_PATH.name),
    }
