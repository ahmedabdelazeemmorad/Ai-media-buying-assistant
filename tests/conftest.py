"""Shared pytest fixtures.

A session-scoped fixture trains all four models on a small synthetic dataset
into a temporary directory once, so model-dependent tests run quickly without
touching the real ``models/`` artifacts.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.data.data_generator import generate_campaign_data
from src.inference.predictor import EngagementForecast, PredictionResult


@pytest.fixture(scope="session", autouse=True)
def isolated_db(tmp_path_factory):
    """Point the whole test session at a throwaway SQLite database.

    Mutates the settings singleton and clears the cached engine/session factory
    so no test touches the real ``data/media_buying.db``.
    """
    from src.config import settings
    from src.db import base

    db_file = tmp_path_factory.mktemp("db") / "test.db"
    settings.database_url = f"sqlite:///{db_file.as_posix()}"
    base.get_engine.cache_clear()
    base._session_factory.cache_clear()
    base.init_db()
    yield


@pytest.fixture(scope="session")
def populated_db(isolated_db) -> int:
    """Load mock campaigns into the test DB and seed the admin user."""
    from src.auth.service import ensure_seed_admin
    from src.db.base import session_scope
    from src.db.repository import count_campaign_records
    from src.etl import ETLPipeline

    ETLPipeline(sources=["meta", "tiktok"]).run(limit=150, auto_train=False)
    ensure_seed_admin()
    with session_scope() as s:
        return count_campaign_records(s)


@pytest.fixture(scope="session")
def sample_df():
    """A synthetic campaign DataFrame for pure-analytics tests."""
    return generate_campaign_data(n_rows=600, seed=11)


@pytest.fixture(scope="session")
def sample_campaign() -> dict:
    """A valid campaign brief used across tests."""
    return {
        "platform": "Instagram",
        "budget": 500.0,
        "objective": "Sales",
        "audience_age": 28,
        "gender": "All",
        "location": "US",
        "ad_type": "Video",
        "industry": "E-commerce",
        "day": "Saturday",
        "hour": 20,
    }


@pytest.fixture
def sample_prediction() -> PredictionResult:
    """A representative prediction result for scorer/recommender tests."""
    return PredictionResult(
        ctr=0.04,
        cpc=0.8,
        engagement=EngagementForecast(likes=300, comments=30, shares=20),
        conversions=40,
        estimated_clicks=625.0,
        estimated_impressions=15_625.0,
    )


@pytest.fixture(scope="session")
def trained_model_dir(tmp_path_factory) -> Path:
    """Train all models on a small dataset into a temp dir (session-scoped)."""
    from src.training.train import TrainingPipeline

    model_dir = tmp_path_factory.mktemp("models")
    data_dir = tmp_path_factory.mktemp("data")
    data_path = data_dir / "campaigns.csv"
    generate_campaign_data(n_rows=2_000, seed=7).to_csv(data_path, index=False)

    pipeline = TrainingPipeline(data_path=data_path, model_dir=model_dir)
    pipeline.run()
    return model_dir
