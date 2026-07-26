"""Task 2 — FastAPI service for the county budget absorption model.

Endpoints:
  GET  /                service info + link to Swagger UI
  GET  /health          liveness probe
  GET  /model/info      metadata of the currently loaded model
  POST /predict         predict development budget absorption for a county
  POST /retrain         retrain the model with new data streamed as JSON
  POST /retrain/upload  retrain the model with new data uploaded as a CSV file

Swagger UI (interactive docs): /docs
"""

import io

import pandas as pd
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from api.core import model_service, training
from api.core.config import CORS_KWARGS
from api.schemas.prediction import (CountyRecord, PredictionRequest,
                                    PredictionResponse, RetrainRequest,
                                    RetrainResponse)

app = FastAPI(
    title="Kenya County Budget Absorption API",
    description=(
        "Predicts the % of a county's development budget that gets absorbed, "
        "from budget transparency, public participation quality and citizen "
        "access barriers (internet use, rurality). Trained on real data from "
        "IBP Kenya (CBTS 2023), KNBS (2019 Census) and the Office of the "
        "Controller of Budget (FY 2021/22–2023/24)."
    ),
    version="1.0.0",
)

# CORS middleware
app.add_middleware(CORSMiddleware, **CORS_KWARGS)


@app.get("/")
def root():
    return {
        "service": "Kenya County Budget Absorption API",
        "docs": "/docs",
        "endpoints": ["/predict", "/retrain", "/retrain/upload",
                      "/model/info", "/health"],
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/model/info")
def model_info():
    return model_service.get_meta()


@app.post("/predict", response_model=PredictionResponse)
def predict(request: PredictionRequest):
    prediction = model_service.predict(request)
    meta = model_service.get_meta()
    return PredictionResponse(
        predicted_dev_absorption_pct=round(prediction, 2),
        model=meta["best_model"],
        model_test_r2=meta["test_r2"],
        inputs=request,
    )


@app.post("/retrain", response_model=RetrainResponse)
def retrain_stream(request: RetrainRequest):
    """Retrain from new data STREAMED to the API as JSON records."""
    try:
        return training.retrain(request.records)
    except training.RetrainUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.post("/retrain/upload", response_model=RetrainResponse)
async def retrain_upload(file: UploadFile):
    """Retrain from new data UPLOADED as a CSV file.

    CSV columns: county, fiscal_year, transparency_score,
    public_participation_score, internet_use_pct, rural_pop_pct,
    dev_absorption_pct
    """
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")
    try:
        df = pd.read_csv(io.BytesIO(await file.read()))
        records = [CountyRecord(**row) for row in df.to_dict(orient="records")]
    except Exception as exc:  # validation/parsing problems -> 422-style error
        raise HTTPException(status_code=422, detail=f"Invalid CSV data: {exc}")
    if not records:
        raise HTTPException(status_code=400, detail="CSV contained no rows")
    try:
        return training.retrain(records)
    except training.RetrainUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
