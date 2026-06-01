# 📈 AI Media Buying Assistant

A production-ready machine-learning system that **predicts advertising campaign
performance before launch** and gives media buyers **AI-powered, actionable
recommendations**.

Given a campaign brief (platform, budget, objective, audience, creative, timing)
the system predicts CTR, CPC, engagement and conversions, computes a single
**0–100 campaign score**, and explains how to improve the campaign.

> **v2.0 — Enterprise Platform.** The project now includes multi-platform API
> integrations (Meta, Google Ads, Instagram, TikTok), automated ETL into
> PostgreSQL, auto-retraining, SHAP explainability, a campaign ranking engine, an
> LLM (OpenAI) insights & chat engine, JWT authentication with role-based access,
> model monitoring (data drift / PSI), a 10-module modern analytics dashboard
> (Streamlit MVP + Next.js production frontend + Plotly Dash), Docker Compose and
> GitHub Actions CI/CD. **Everything runs with zero external credentials** thanks
> to mock data, a SQLite fallback, and offline fallbacks for SHAP/LLM/exports.

---

## 🏢 v2.0 Enterprise Capabilities

| Area | What it does | Module |
|------|--------------|--------|
| **Platform integrations** | Meta, Google Ads, Instagram, TikTok clients (live + mock mode) | `src/integrations/` |
| **Automated ETL** | Extract → normalise → validate → upsert into PostgreSQL | `src/etl/` |
| **Auto-training** | Retrains models from DB data past a row threshold | `src/training/auto_train.py` |
| **SHAP explainability** | Global + per-prediction feature impact (importance fallback) | `src/explain/` |
| **Ranking engine** | Rank N campaigns by score/CTR/CPC/conversions/engagement | `src/ranking/` |
| **LLM engine** | OpenAI insights + chat assistant (offline template fallback) | `src/llm/` |
| **Auth + RBAC** | JWT login, 3 roles (admin/analyst/viewer), permission matrix | `src/auth/` |
| **Model monitoring** | PSI data-drift + performance snapshots persisted to DB | `src/monitoring/` |
| **Advanced analytics** | KPIs, health, forecasting, geo, segmentation, what-if | `src/analytics/` |
| **Exports** | Excel & PDF (CSV/HTML fallbacks) | `src/export/` |

### Analytics dashboard modules (Streamlit, dark mode)
Executive KPIs · Campaign Health · AI Insights · Forecasting · Geographic
Heatmaps · Audience Segmentation · What-If Simulator · SHAP Explainability ·
Campaign Comparison · AI Chat Assistant.

### Frontends
- **Streamlit** (MVP) — `dashboard/` multipage app, dark SaaS theme, Plotly.
- **Next.js** (production) — `frontend/` (Plotly + ECharts + AG Grid, JWT auth).
- **Plotly Dash** (alternative) — `dash_app/app.py`.

### Quickstart (v2)
```bash
pip install -r requirements.txt
python -m src.etl.pipeline --limit 1000 --auto-train   # populate DB + train
uvicorn api.main:app --reload                          # API → :8000/docs
streamlit run dashboard/app.py                         # dashboard → :8501
# Optional production frontend:
cd frontend && npm install && npm run dev              # → :3000
```
Default seed admin (created on first API start): **admin@example.com / admin12345**.

```bash
# Auth → token → call a protected analytics endpoint
TOKEN=$(curl -s -X POST localhost:8000/auth/login \
  -d 'username=admin@example.com&password=admin12345' | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")
curl -s localhost:8000/analytics/kpis -H "Authorization: Bearer $TOKEN"
```

### Going live with real platform data
Set `INTEGRATIONS_MOCK=false` and provide the relevant credentials in `.env`
(`META_ACCESS_TOKEN`, `GOOGLE_ADS_*`, `INSTAGRAM_*`, `TIKTOK_*`). The ETL
pipeline and unified schema are unchanged — only the data source switches.

### Full stack with Docker
```bash
docker compose up --build        # db + api + dashboard + frontend + mlflow
docker compose run --rm etl      # one-shot ETL + auto-train job
```

---

## ✨ Features

| # | Capability | Output |
|---|------------|--------|
| 1 | **CTR Prediction** | Predicted click-through rate |
| 2 | **CPC Prediction** | Predicted cost per click |
| 3 | **Engagement Prediction** | Predicted likes, comments, shares |
| 4 | **Conversion Prediction** | Expected conversions |
| 5 | **Campaign Scoring** | 0–100 score + rating: *Excellent / Good / Average / Weak* |
| 6 | **Recommendation Engine** | Prioritised, explainable advice (e.g. *use video*, *narrow audience*, *change posting time*, *increase budget*) |

**Inputs:** Platform · Budget · Objective · Audience Age · Gender · Location ·
Ad Type · Industry · Day · Hour.

---

## 🧱 Architecture

```
                    ┌──────────────┐      ┌──────────────────┐
  Campaign brief →  │  FastAPI     │ ───► │ MediaBuyingService│
                    │  / Streamlit │      └────────┬──────────┘
                    └──────────────┘               │
                                       ┌───────────┼───────────────┐
                                       ▼           ▼               ▼
                                ┌────────────┐ ┌────────┐  ┌──────────────┐
                                │ Predictor  │ │ Scorer │  │ Recommender  │
                                │ (4 models) │ │ 0–100  │  │ (rule engine)│
                                └─────┬──────┘ └────────┘  └──────────────┘
                                      ▼
                          CTR · CPC · Engagement · Conversion
```

Each model is a scikit-learn `Pipeline(preprocessor → gradient-boosted regressor)`
persisted as a single `joblib` artifact, so inference needs no separate feature
code. Training is tracked with **MLflow**.

| Model | Algorithm | Target(s) |
|-------|-----------|-----------|
| `CTRModel` | XGBoost | `ctr` |
| `CPCModel` | LightGBM | `cpc` |
| `EngagementModel` | LightGBM (multi-output) | `likes`, `comments`, `shares` |
| `ConversionModel` | XGBoost (Poisson) | `conversions` |

---

## 📂 Project Structure

```
ai-media-buying-assistant/
├── data/                     # Datasets + SCHEMA.md (generated CSV lives here)
├── notebooks/                # 01_eda.ipynb — exploratory analysis
├── src/
│   ├── config.py             # Pydantic settings (env-driven)
│   ├── logger.py             # Central logging
│   ├── exceptions.py         # Custom exception hierarchy
│   ├── service.py            # MediaBuyingService orchestrator
│   ├── data/                 # schema, generator, loader, preprocessor
│   ├── models/               # base_model + ctr/cpc/engagement/conversion
│   ├── inference/            # CampaignPredictor (prediction pipeline)
│   ├── recommendation/       # scorer + recommender
│   └── training/             # train.py (training pipeline + MLflow)
├── api/                      # FastAPI app + Pydantic schemas
├── dashboard/                # Streamlit app
├── tests/                    # pytest suite
├── models/                   # Saved .joblib artifacts
├── mlruns/                   # MLflow tracking store
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── pyproject.toml
└── requirements.txt
```

---

## 🚀 Quickstart

### 1. Install (Python 3.12)

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate
# Unix:     source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Train the models

This generates a synthetic dataset (if none exists), trains all four models,
logs to MLflow, and saves artifacts to `models/`.

```bash
python -m src.training.train --rows 20000
```

### 3. Run the API

```bash
uvicorn api.main:app --reload
# Interactive docs: http://localhost:8000/docs
```

### 4. Run the dashboard

```bash
streamlit run dashboard/app.py
# http://localhost:8501
```

### 5. (Optional) Inspect experiments in MLflow

```bash
mlflow ui --backend-store-uri file:./mlruns
# http://localhost:5000
```

> On Unix/macOS with `make`, the same steps are `make install`, `make train`,
> `make api`, `make dashboard`, `make mlflow`.

---

## 🐳 Docker

Build and launch the full stack (PostgreSQL + API + dashboard + MLflow UI):

```bash
docker compose up --build
```

| Service   | URL                        |
|-----------|----------------------------|
| API       | http://localhost:8000/docs |
| Dashboard | http://localhost:8501      |
| MLflow    | http://localhost:5000      |
| Postgres  | localhost:5432             |

Models are trained during the image build so containers ship ready-to-serve.

---

## 🔌 API Reference

| Method | Path        | Description |
|--------|-------------|-------------|
| `GET`  | `/health`   | Liveness + model-readiness probe | public |
| `GET`  | `/options`  | Allowed categorical values (for UI dropdowns) | public |
| `POST` | `/predict`  | Raw predictions (CTR, CPC, engagement, conversions) | public |
| `POST` | `/score`    | 0–100 score + rating | public |
| `POST` | `/analyze`  | Full bundle: predictions + score + recommendations | public |
| `POST` | `/auth/login` | OAuth2 password login → JWT | public |
| `POST` | `/auth/register` | Create user | admin |
| `GET`  | `/auth/me` · `/auth/users` | Current user · list users | auth · admin |
| `GET`  | `/integrations/status` | Configured platforms + mock mode | public |
| `POST` | `/integrations/etl` | Trigger multi-platform ETL | admin |
| `GET`  | `/analytics/kpis` `/health` `/geo` `/segments` | Analytics | view_dashboard |
| `POST` | `/analytics/forecast` | Metric forecast | view_dashboard |
| `GET`  | `/analytics/export?fmt=excel\|pdf` | Export report | export_data |
| `POST` | `/explain` · `/insights` | SHAP impacts · LLM narrative | run_prediction |
| `POST` | `/ranking/rank` | Rank multiple campaigns | run_ranking |
| `POST` | `/chat` | AI chat assistant | auth |
| `GET`  | `/monitoring/records` `/drift` | Monitoring snapshots / drift | view_monitoring |
| `POST` | `/monitoring/retrain` | Retrain from DB | admin |

(The last column is the required permission; public endpoints need no token.)

### Example

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
        "platform": "Instagram",
        "budget": 500.0,
        "objective": "Sales",
        "audience_age": 28,
        "gender": "All",
        "location": "US",
        "ad_type": "Video",
        "industry": "E-commerce",
        "day": "Saturday",
        "hour": 20
      }'
```

```jsonc
{
  "prediction": {
    "ctr": 0.041, "cpc": 0.83,
    "engagement": {"likes": 312, "comments": 28, "shares": 17, "total": 357},
    "conversions": 31,
    "estimated_clicks": 602.4, "estimated_impressions": 14692.0
  },
  "score": {"score": 78.4, "rating": "Good",
            "components": {"ctr": 82.0, "cpc": 85.1, "engagement": 71.0, "conversion": 64.2}},
  "recommendations": [
    {"title": "Boost engagement", "detail": "...", "severity": "low", "category": "engagement"}
  ]
}
```

---

## 🧮 Scoring Methodology

The 0–100 score is a weighted blend of four normalised sub-scores:

| Component | Weight | Full-marks benchmark |
|-----------|--------|----------------------|
| CTR | 0.35 | 5% CTR |
| CPC | 0.25 | ≤ $0.10 (worst at $5.00) |
| Engagement | 0.20 | 0.6 interactions / click |
| Conversion | 0.20 | 5% conversion rate |

**Rating:** ≥ 80 Excellent · ≥ 60 Good · ≥ 40 Average · < 40 Weak.
Benchmarks and weights live in `src/recommendation/scorer.py` and are trivial to
tune.

---

## 🧪 Testing

```bash
pytest                 # run the suite
pytest --cov=src --cov=api --cov-report=term-missing
```

The suite covers data generation/validation, preprocessing, scoring,
recommendations, model training/persistence, the prediction pipeline and all API
endpoints. A session-scoped fixture trains small models into a temp directory so
tests are self-contained.

---

## 🛠️ Configuration

All settings are environment-driven (see `.env.example`). Copy it to `.env` and
adjust as needed:

```bash
cp .env.example .env
```

Key variables: `LOG_LEVEL`, `MODEL_DIR`, `DATA_DIR`, `MLFLOW_TRACKING_URI`,
`MLFLOW_EXPERIMENT_NAME`, `API_URL`, `DATABASE_URL`.

---

## 🔁 Using Real Data

Replace `data/campaigns.csv` with real campaign data using the **same column
names** documented in [`data/SCHEMA.md`](data/SCHEMA.md), then re-run the
training pipeline. No code changes are required — `src/data/schema.py` is the
single source of truth for the feature contract.

---

## 🧰 Tech Stack

Python 3.12 · FastAPI · Streamlit · Pandas · NumPy · scikit-learn · XGBoost ·
LightGBM · MLflow · PostgreSQL · Docker · pytest.

---

## 📜 License

MIT — provided as a reference/educational implementation.
