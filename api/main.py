"""FastAPI application exposing the AI Media Buying Assistant.

Endpoints:
    GET  /health           Liveness + model-readiness probe.
    GET  /options          Allowed categorical values for UI dropdowns.
    POST /predict          CTR/CPC/engagement/conversion predictions only.
    POST /score            Predictions + 0-100 score + rating.
    POST /analyze          Full analysis: prediction + score + recommendations.

Models are loaded once during application startup (lazily re-attempted if the
artifacts were not present at boot).
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status

from api.schemas import (
    AnalysisResponse,
    CampaignRequest,
    HealthResponse,
    OptionsResponse,
    PredictionResponse,
    ScoreResponse,
)
from src.config import settings
from src.exceptions import ModelLoadError, MediaBuyingError
from src.logger import get_logger
from src.service import MediaBuyingService

logger = get_logger(__name__)

# Singleton service shared across requests.
service = MediaBuyingService()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Init DB + seed admin, then load models (degrading gracefully)."""
    try:
        from src.auth.service import ensure_seed_admin

        ensure_seed_admin()
    except Exception as exc:  # noqa: BLE001 - never block startup on seeding
        logger.warning("Seed/admin init skipped: %s", exc)
    try:
        service.load()
        logger.info("Models loaded — API ready.")
    except ModelLoadError as exc:
        logger.warning(
            "Models not loaded at startup (%s). Train models, then call "
            "endpoints — they will lazy-load on first request.", exc
        )
    yield
    logger.info("API shutting down.")


app = FastAPI(
    title=settings.app_name,
    description=(
        "Predict ad campaign performance, explain it with SHAP, rank campaigns, "
        "run multi-platform ETL, and get AI-powered recommendations."
    ),
    version="2.0.0",
    lifespan=lifespan,
)

# CORS for the Next.js / external dashboards.
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount feature routers.
from api.routers import (  # noqa: E402
    analytics as analytics_router,
    auth as auth_router,
    insights as insights_router,
    integrations as integrations_router,
    monitoring as monitoring_router,
)

app.include_router(auth_router.router)
app.include_router(integrations_router.router)
app.include_router(analytics_router.router)
app.include_router(insights_router.router)
app.include_router(monitoring_router.router)


def _ensure_ready() -> None:
    """Lazy-load models on first use; raise 503 if still unavailable."""
    if service.is_ready:
        return
    try:
        service.load()
    except ModelLoadError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Models unavailable — run the training pipeline first. ({exc})",
        ) from exc


@app.get("/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    """Liveness and model-readiness probe."""
    return HealthResponse(status="ok", models_loaded=service.is_ready)


@app.get("/options", response_model=OptionsResponse, tags=["system"])
def options() -> OptionsResponse:
    """Return allowed categorical values for building UI forms."""
    return OptionsResponse()


@app.post("/predict", response_model=PredictionResponse, tags=["inference"])
def predict(request: CampaignRequest) -> PredictionResponse:
    """Return raw performance predictions for a campaign."""
    _ensure_ready()
    try:
        analysis = service.analyze(request.model_dump())
    except MediaBuyingError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _to_prediction_response(analysis.prediction)


@app.post("/score", response_model=ScoreResponse, tags=["inference"])
def score(request: CampaignRequest) -> ScoreResponse:
    """Return the 0-100 campaign score and rating."""
    _ensure_ready()
    try:
        analysis = service.analyze(request.model_dump())
    except MediaBuyingError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ScoreResponse(**analysis.score.to_dict())


@app.post("/analyze", response_model=AnalysisResponse, tags=["inference"])
def analyze(request: CampaignRequest) -> AnalysisResponse:
    """Return the full analysis: predictions, score and recommendations."""
    _ensure_ready()
    try:
        analysis = service.analyze(request.model_dump())
    except MediaBuyingError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return AnalysisResponse(**analysis.to_dict())


def _to_prediction_response(prediction) -> PredictionResponse:
    data = prediction.to_dict()
    eng = data["engagement"]
    eng["total"] = eng["likes"] + eng["comments"] + eng["shares"]
    return PredictionResponse(**data)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
    )
