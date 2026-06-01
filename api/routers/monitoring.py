"""Model monitoring endpoints (drift, performance history, retraining)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.deps import get_db, require_permission
from src.auth.rbac import Permission
from src.data.data_generator import generate_campaign_data
from src.db.models import User
from src.db.repository import load_campaign_dataframe, recent_monitoring
from src.monitoring import ModelMonitor

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@router.get("/records")
def records(
    limit: int = 100,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.VIEW_MONITORING)),
) -> list[dict]:
    """Return recent monitoring snapshots."""
    recs = recent_monitoring(db, limit=limit)
    return [
        {
            "created_at": r.created_at.isoformat(),
            "model_name": r.model_name,
            "metric_name": r.metric_name,
            "metric_value": r.metric_value,
            "status": r.status,
        }
        for r in recs
    ]


@router.get("/drift")
def drift(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.VIEW_MONITORING)),
) -> dict:
    """Compute data drift (PSI) of stored data vs. a reference distribution."""
    current = load_campaign_dataframe(db)
    reference = generate_campaign_data(n_rows=max(len(current), 500), seed=42)
    report = ModelMonitor(persist=True).compute_drift(reference, current)
    return report.to_dict()


@router.post("/retrain")
def retrain(
    _: User = Depends(require_permission(Permission.TRIGGER_TRAINING)),
) -> dict:
    """Retrain all models from database data (admin only)."""
    from src.training.auto_train import retrain_from_db

    results = retrain_from_db()
    monitor = ModelMonitor(persist=True)
    for r in results:
        monitor.record_performance(r.model_name, r.metrics)
    # Reload the live service so new artifacts take effect immediately.
    from api.main import service

    service.load()
    return {"retrained": [r.model_name for r in results],
            "metrics": {r.model_name: r.metrics for r in results}}
