from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]  
MODEL_DIR = BACKEND_DIR / "model"
DATA_PATH = MODEL_DIR / "data" / "kenya_governance_panel.csv"
MODEL_PATH = MODEL_DIR / "output" / "best_model.joblib"
METADATA_PATH = MODEL_DIR / "output" / "model_metadata.json"

ALLOWED_ORIGINS = [
    "http://localhost:8080",  
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:8080",
]

CORS_KWARGS = {
    "allow_origins": ALLOWED_ORIGINS,
    "allow_credentials": False,
    "allow_methods": ["GET", "POST"],
    "allow_headers": ["Content-Type", "Authorization"],
}
