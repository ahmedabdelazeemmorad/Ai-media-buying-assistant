"""AI insights, SHAP explainability, ranking and chat endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from api.deps import get_current_user, require_permission
from api.schemas import (
    ChatRequest,
    ChatResponse,
    ExplainResponse,
    InsightRequest,
    RankRequest,
)
from src.auth.rbac import Permission
from src.db.models import User
from src.exceptions import MediaBuyingError
from src.explain import ModelExplainer
from src.llm import LLMEngine
from src.ranking import CampaignRankingEngine
from src.ranking.engine import RankingObjective

router = APIRouter(tags=["insights"])

_llm = LLMEngine()


def _service():
    """Return the loaded global service from the app module."""
    from api.main import service, _ensure_ready

    _ensure_ready()
    return service


@router.post("/explain", response_model=ExplainResponse)
def explain(
    payload: InsightRequest,
    _: User = Depends(require_permission(Permission.RUN_PREDICTION)),
) -> ExplainResponse:
    """Return SHAP (or fallback) feature contributions for the CTR model."""
    service = _service()
    explainer = ModelExplainer(service.predictor.ctr_model)
    explanation = explainer.explain(payload.model_dump())
    return ExplainResponse(**explanation.to_dict())


@router.post("/insights")
def insights(
    payload: InsightRequest,
    _: User = Depends(require_permission(Permission.RUN_PREDICTION)),
) -> dict:
    """Generate an AI narrative insight (LLM or template fallback)."""
    service = _service()
    campaign = payload.model_dump()
    analysis = service.analyze(campaign)
    explanation = ModelExplainer(service.predictor.ctr_model).explain(campaign).to_dict()
    text = _llm.generate_insights(campaign, analysis, explanation)
    return {"insight": text, "llm_live": _llm.is_live}


@router.post("/ranking/rank")
def rank(
    payload: RankRequest,
    _: User = Depends(require_permission(Permission.RUN_RANKING)),
) -> list[dict]:
    """Rank multiple campaigns by the chosen objective."""
    service = _service()
    engine = CampaignRankingEngine(service)
    try:
        ranked = engine.rank(
            [c.model_dump() for c in payload.campaigns],
            objective=RankingObjective(payload.objective),
        )
    except MediaBuyingError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return [r.to_dict() for r in ranked]


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    user: User = Depends(get_current_user),
) -> ChatResponse:
    """Ask the AI chat assistant a question (any authenticated user)."""
    answer = _llm.chat(payload.question, context=payload.context)
    return ChatResponse(answer=answer, llm_live=_llm.is_live)
