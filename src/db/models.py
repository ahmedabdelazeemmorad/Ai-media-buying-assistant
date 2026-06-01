"""ORM models.

The central table is :class:`CampaignRecord`, a flat row containing every
feature and target column (see ``src.data.schema``) plus integration metadata.
This single shape feeds the training pipeline, analytics and ranking directly.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """Application user with a single role (RBAC)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(255), default="")
    hashed_password: Mapped[str] = mapped_column(String(512))
    role: Mapped[str] = mapped_column(String(32), default="viewer")
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class CampaignRecord(Base):
    """A unified, platform-agnostic campaign performance record."""

    __tablename__ = "campaign_records"
    __table_args__ = (
        UniqueConstraint("source", "external_id", name="uq_source_external_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    # ---- Integration metadata ----
    source: Mapped[str] = mapped_column(String(32), index=True)       # meta/google/...
    external_id: Mapped[str] = mapped_column(String(128), index=True)  # platform campaign id
    name: Mapped[str] = mapped_column(String(255), default="")
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    # ---- Features (mirror src.data.schema.FEATURE_COLUMNS) ----
    platform: Mapped[str] = mapped_column(String(32), index=True)
    objective: Mapped[str] = mapped_column(String(32))
    gender: Mapped[str] = mapped_column(String(16))
    location: Mapped[str] = mapped_column(String(32), index=True)
    ad_type: Mapped[str] = mapped_column(String(32))
    industry: Mapped[str] = mapped_column(String(32), index=True)
    day: Mapped[str] = mapped_column(String(16))
    budget: Mapped[float] = mapped_column(Float)
    audience_age: Mapped[int] = mapped_column(Integer)
    hour: Mapped[int] = mapped_column(Integer)

    # ---- Targets (mirror src.data.schema.ALL_TARGET_COLUMNS) ----
    ctr: Mapped[float] = mapped_column(Float)
    cpc: Mapped[float] = mapped_column(Float)
    likes: Mapped[int] = mapped_column(Integer)
    comments: Mapped[int] = mapped_column(Integer)
    shares: Mapped[int] = mapped_column(Integer)
    conversions: Mapped[int] = mapped_column(Integer)


class Prediction(Base):
    """A stored model prediction + score for monitoring/auditing."""

    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    payload_json: Mapped[str] = mapped_column(String(4096))   # input campaign brief
    ctr: Mapped[float] = mapped_column(Float)
    cpc: Mapped[float] = mapped_column(Float)
    conversions: Mapped[int] = mapped_column(Integer)
    score: Mapped[float] = mapped_column(Float)
    rating: Mapped[str] = mapped_column(String(16))


class MonitoringRecord(Base):
    """A snapshot of model/data health captured by the monitoring module."""

    __tablename__ = "monitoring_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    model_name: Mapped[str] = mapped_column(String(32), index=True)
    metric_name: Mapped[str] = mapped_column(String(64))   # e.g. psi, r2, prediction_mean
    metric_value: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(16), default="ok")  # ok/warn/alert


class ChatMessage(Base):
    """Persisted AI chat-assistant turns."""

    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    role: Mapped[str] = mapped_column(String(16))   # user/assistant
    content: Mapped[str] = mapped_column(String(8192))
