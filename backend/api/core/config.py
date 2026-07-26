from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]  
MODEL_DIR = BACKEND_DIR / "model"
DATA_PATH = MODEL_DIR / "data" / "kenya_governance_panel.csv"
MODEL_PATH = MODEL_DIR / "output" / "best_model.joblib"
METADATA_PATH = MODEL_DIR / "output" / "model_metadata.json"


# to a public domain, add that domain to ALLOWED_ORIGINS below.
ALLOWED_ORIGINS: list[str] = []
ALLOW_ORIGIN_REGEX = r"https?://(localhost|127\.0\.0\.1)(:\d+)?"

CORS_KWARGS = {
    "allow_origins": ALLOWED_ORIGINS,
    "allow_origin_regex": ALLOW_ORIGIN_REGEX,
    "allow_credentials": False,
    "allow_methods": ["GET", "POST"],
    "allow_headers": ["Content-Type", "Authorization"],
}
