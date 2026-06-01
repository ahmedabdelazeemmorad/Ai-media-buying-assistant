"""SQLAlchemy engine / session management.

Uses the configured :pyattr:`Settings.db_url`, which resolves to PostgreSQL when
``DATABASE_URL`` is set and otherwise to a local SQLite file. SQLite needs
``check_same_thread=False`` so the engine can be shared across FastAPI threads.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from src.config import settings
from src.logger import get_logger

logger = get_logger(__name__)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


@lru_cache
def get_engine() -> Engine:
    """Return a cached SQLAlchemy engine for the configured database."""
    url = settings.db_url
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, future=True, pool_pre_ping=True, connect_args=connect_args)
    logger.info("Database engine created (%s)", url.split("@")[-1])
    return engine


@lru_cache
def _session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False, future=True)


def init_db() -> None:
    """Create all tables (idempotent). Imports models to register metadata."""
    from src.db import models  # noqa: F401  (registers tables on Base.metadata)

    Base.metadata.create_all(bind=get_engine())
    logger.info("Database schema initialised")


def get_session() -> Session:
    """Return a new session (caller is responsible for closing)."""
    return _session_factory()()


@contextmanager
def session_scope() -> Iterator[Session]:
    """Transactional scope: commits on success, rolls back on error."""
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
