"""Smoke test for the API — exercises every endpoint against a running server.

"""

import sys

import requests

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"


def main() -> None:
    print(f"Target: {BASE}\n")

    r = requests.get(f"{BASE}/health"); assert r.status_code == 200
    print("GET /health              ->", r.json())

    r = requests.get(f"{BASE}/model/info"); assert r.status_code == 200
    print("GET /model/info          -> model:", r.json()["best_model"])

    payload = {
        "transparency_score": 60,
        "public_participation_score": 10,
        "internet_use_pct": 20.0,
        "rural_pop_pct": 80.0,
        "fiscal_year": "2023/24",
    }
    r = requests.post(f"{BASE}/predict", json=payload); assert r.status_code == 200
    print("POST /predict            ->", r.json()["predicted_dev_absorption_pct"], "% predicted")

    bad = {**payload, "transparency_score": 150}
    r = requests.post(f"{BASE}/predict", json=bad); assert r.status_code == 422
    print("POST /predict (invalid)  -> 422 rejected, as required")

    print("\nAll checks passed.")


if __name__ == "__main__":
    main()
