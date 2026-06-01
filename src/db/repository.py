"""Data-access helpers (repository pattern) over the ORM models.

Keeps SQLAlchemy query details out of the business logic. All functions accept
an explicit :class:`~sqlalchemy.orm.Session` so callers control transaction
boundaries (e.g. via :func:`src.db.base.session_scope`).
"""

from __future__ import annotations

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from src.data.schema import ALL_TARGET_COLUMNS, FEATURE_COLUMNS
from src.db.models import CampaignRecord, MonitoringRecord, Prediction
from src.logger import get_logger

logger = get_logger(__name__)

_RECORD_COLUMNS = ["source", "external_id", "name"] + FEATURE_COLUMNS + ALL_TARGET_COLUMNS


def upsert_campaign_records(session: Session, records: list[dict]) -> int:
    """Insert or update campaign records keyed by ``(source, external_id)``.

    Uses a dialect-aware upsert (SQLite/PostgreSQL ``ON CONFLICT``); falls back
    to a row-by-row merge for other backends.

    Returns:
        The number of records processed.
    """
    if not records:
        return 0

    rows = [{k: r.get(k) for k in _RECORD_COLUMNS} for r in records]
    dialect = session.bind.dialect.name if session.bind else ""

    if dialect in {"sqlite", "postgresql"}:
        if dialect == "sqlite":
            stmt = sqlite_insert(CampaignRecord).values(rows)
            update_cols = {c: stmt.excluded[c] for c in _RECORD_COLUMNS
                           if c not in {"source", "external_id"}}
            stmt = stmt.on_conflict_do_update(
                index_elements=["source", "external_id"], set_=update_cols
            )
        else:  # postgresql
            from sqlalchemy.dialects.postgresql import insert as pg_insert

            stmt = pg_insert(CampaignRecord).values(rows)
            update_cols = {c: stmt.excluded[c] for c in _RECORD_COLUMNS
                           if c not in {"source", "external_id"}}
            stmt = stmt.on_conflict_do_update(
                index_elements=["source", "external_id"], set_=update_cols
            )
        session.execute(stmt)
    else:  # pragma: no cover - generic fallback
        for row in rows:
            session.merge(CampaignRecord(**row))

    logger.info("Upserted %s campaign records", len(rows))
    return len(rows)


def count_campaign_records(session: Session) -> int:
    """Return the total number of stored campaign records."""
    return int(session.scalar(select(func.count()).select_from(CampaignRecord)) or 0)


def load_campaign_dataframe(session: Session, source: str | None = None) -> pd.DataFrame:
    """Load campaign records into a DataFrame with feature/target columns.

    Args:
        source: Optional platform filter (e.g. ``"meta"``).
    """
    stmt = select(CampaignRecord)
    if source:
        stmt = stmt.where(CampaignRecord.source == source)
    records = session.scalars(stmt).all()

    cols = ["id", "source", "external_id", "name"] + FEATURE_COLUMNS + ALL_TARGET_COLUMNS
    data = [{c: getattr(r, c) for c in cols} for r in records]
    return pd.DataFrame(data, columns=cols)


def save_prediction(session: Session, **kwargs) -> Prediction:
    """Persist a prediction record and return it."""
    pred = Prediction(**kwargs)
    session.add(pred)
    session.flush()
    return pred


def save_monitoring_record(session: Session, **kwargs) -> MonitoringRecord:
    """Persist a monitoring snapshot and return it."""
    rec = MonitoringRecord(**kwargs)
    session.add(rec)
    session.flush()
    return rec


def recent_monitoring(session: Session, limit: int = 100) -> list[MonitoringRecord]:
    """Return the most recent monitoring records."""
    stmt = select(MonitoringRecord).order_by(MonitoringRecord.created_at.desc()).limit(limit)
    return list(session.scalars(stmt).all())
