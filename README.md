# Kenya County Budget Absorption Predictor

## Mission & Problem

Many Kenyan counties under-absorb their development budgets, hurting service delivery. This project builds a regression model that predicts the percentage of a county's development budget likely to be absorbed, based on budget transparency, public participation, internet use and rural population. It exposes the model through a public REST API and a Flutter mobile app for easy interaction.

## Live API & Swagger UI

  - **Base URL:** `https://regression-analysis-amber.vercel.app`
- **Swagger UI (interactive docs):** `https://regression-analysis-amber.vercel.app/docs`
- **Prediction endpoint:** `POST /predict`

### Example request

```bash
curl -X POST https://regression-analysis-amber.vercel.app/predict \
  -H "Content-Type: application/json" \
  -d '{
    "transparency_score": 60,
    "public_participation_score": 10,
    "internet_use_pct": 20,
    "rural_pop_pct": 80,
    "fiscal_year": "2023/24"
  }'
```

### Example response

```json
{
  "predicted_dev_absorption_pct": 72.35,
  "model": "GradientBoostingRegressor",
  "model_test_r2": 0.81,
  "inputs": { ... }
}
```

## Demo Video

-https://drive.google.com/file/d/1ZqSCSk78oTTXVpWQQ9ujnGMeGRueTVIy/view?usp=sharing
 

## Run the Mobile App

The mobile app is a Flutter project located in the `app/` folder.

### Steps

1. Open a terminal in the `app/` directory:

   ```bash
   cd app
   ```

2. Install dependencies:

   ```bash
   flutter pub get
   ```

3. Run the app:

   ```bash
   flutter run
   ```

   To run against a local backend instead of the deployed API:

   ```bash
   flutter run --dart-define=API_URL=http://localhost:8000
   ```


## Project Structure

```text
.
├── app/           # Flutter mobile application
├── backend/       # FastAPI service and regression model
└── README.md      
```
