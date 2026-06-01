"""Platform integration & ETL endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from api.deps import require_permission
from api.schemas import ETLRunRequest, ETLRunResponse
from src.auth.rbac import Permission
from src.db.models import User
from src.etl import ETLPipeline
from src.integrations.registry import _CLIENTS

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.get("/status")
def status() -> dict:
    """List configured platform integrations and their mock/live mode."""
    from src.config import settings

    return {
        "platforms": list(_CLIENTS),
        "mock_mode": settings.integrations_mock,
    }


@router.post("/etl", response_model=ETLRunResponse)
def run_etl(
    payload: ETLRunRequest,
    _: User = Depends(require_permission(Permission.TRIGGER_ETL)),
) -> ETLRunResponse:
    """Trigger the multi-platform ETL pipeline (admin only)."""
    result = ETLPipeline(sources=payload.sources).run(
        limit=payload.limit, auto_train=payload.auto_train
    )
    return ETLRunResponse(**result.to_dict())
