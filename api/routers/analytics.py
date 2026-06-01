"""Advanced analytics endpoints (KPIs, health, geo, segmentation, forecast, export)."""

from __future__ import annotations

import pandas as pd
from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from api.deps import get_db, require_permission
from api.schemas import ForecastRequest
from src.analytics import (
    campaign_health,
    executive_kpis,
    forecast_series,
    geo_performance,
    segment_audiences,
)
from src.auth.rbac import Permission
from src.db.models import User
from src.db.repository import load_campaign_dataframe
from src.export import dataframe_to_excel, report_to_pdf

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _load_df(db: Session) -> pd.DataFrame:
    return load_campaign_dataframe(db)


@router.get("/kpis")
def kpis(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.VIEW_DASHBOARD)),
) -> dict:
    """Executive KPIs across all stored campaigns."""
    return executive_kpis(_load_df(db)).to_dict()


@router.get("/health")
def health(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.VIEW_DASHBOARD)),
) -> dict:
    """Aggregate campaign health distribution + per-campaign scores."""
    return campaign_health(_load_df(db))


@router.get("/geo")
def geo(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.VIEW_DASHBOARD)),
) -> list[dict]:
    """Geographic performance aggregation for heatmaps."""
    return geo_performance(_load_df(db)).to_dict(orient="records")


@router.get("/segments")
def segments(
    n: int = 4,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.VIEW_DASHBOARD)),
) -> dict:
    """Audience segmentation profiles."""
    return segment_audiences(_load_df(db), n_segments=n).to_dict()


@router.post("/forecast")
def forecast(
    payload: ForecastRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.VIEW_DASHBOARD)),
) -> dict:
    """Forecast a metric's near-term trend from stored campaign data."""
    df = _load_df(db)
    series = df[payload.metric].tolist() if payload.metric in df.columns else []
    return forecast_series(series, periods=payload.periods).to_dict()


@router.get("/export")
def export(
    fmt: str = "excel",
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.EXPORT_DATA)),
) -> Response:
    """Export campaign data (``fmt=excel``) or a KPI report (``fmt=pdf``)."""
    df = _load_df(db)
    if fmt == "pdf":
        kpis_obj = executive_kpis(df).to_dict()
        kpis_obj.pop("by_platform", None)
        content, media_type, ext = report_to_pdf("Campaign KPI Report", kpis_obj, df.head(40))
    else:
        content, media_type, ext = dataframe_to_excel(df, sheet_name="Campaigns")
    headers = {"Content-Disposition": f'attachment; filename="campaign_report.{ext}"'}
    return Response(content=content, media_type=media_type, headers=headers)
