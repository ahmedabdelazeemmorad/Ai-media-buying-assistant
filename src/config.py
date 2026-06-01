"""Centralised, type-safe application configuration.

All runtime configuration is read from environment variables (optionally via a
``.env`` file) so the same codebase runs unchanged across local, Docker and CI
environments.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root = two levels up from this file (src/config.py -> project root).
PROJECT_ROOT: Path = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    """Strongly-typed settings loaded from the environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        protected_namespaces=(),
    )

    # ---- Application ----
    app_name: str = "AI Media Buying Assistant"
    log_level: str = "INFO"

    # ---- Paths (relative to PROJECT_ROOT unless absolute) ----
    model_dir: str = "models"
    data_dir: str = "data"

    # ---- MLflow ----
    mlflow_tracking_uri: str = "file:./mlruns"
    mlflow_experiment_name: str = "media-buying-assistant"

    # ---- API ----
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_url: str = "http://localhost:8000"

    # ---- Database ----
    # If unset, falls back to a local SQLite file so the app runs with no
    # PostgreSQL server (see :pyattr:`db_url`).
    database_url: str | None = None

    # ---- Authentication / JWT ----
    # NOTE: override jwt_secret_key in production via the environment.
    jwt_secret_key: str = "CHANGE-ME-dev-secret-key-not-for-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 12  # 12 hours
    # Auto-seeded admin account (development convenience).
    seed_admin_email: str = "admin@example.com"
    seed_admin_password: str = "admin12345"

    # ---- LLM / OpenAI ----
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    llm_enabled: bool = True  # falls back to template engine if no key/lib

    # ---- Platform integrations ----
    # When True, integration clients return realistic synthetic data instead of
    # calling live APIs (no credentials required). Set False for live pulls.
    integrations_mock: bool = True
    meta_access_token: str | None = None
    meta_ad_account_id: str | None = None
    google_ads_developer_token: str | None = None
    google_ads_customer_id: str | None = None
    google_ads_refresh_token: str | None = None
    instagram_access_token: str | None = None
    instagram_business_account_id: str | None = None
    tiktok_access_token: str | None = None
    tiktok_advertiser_id: str | None = None

    # ---- ETL / auto-training ----
    # Retrain automatically once this many *new* records have landed since the
    # last successful training run.
    auto_train_min_new_rows: int = 500

    @property
    def model_path(self) -> Path:
        """Absolute directory where trained model artifacts are stored."""
        path = Path(self.model_dir)
        return path if path.is_absolute() else PROJECT_ROOT / path

    @property
    def data_path(self) -> Path:
        """Absolute directory where datasets are stored."""
        path = Path(self.data_dir)
        return path if path.is_absolute() else PROJECT_ROOT / path

    @property
    def db_url(self) -> str:
        """Resolved SQLAlchemy URL, defaulting to local SQLite if unset."""
        if self.database_url:
            return self.database_url
        return f"sqlite:///{(self.data_path / 'media_buying.db').as_posix()}"


@lru_cache
def get_settings() -> Settings:
    """Return a cached singleton :class:`Settings` instance."""
    settings = Settings()
    settings.model_path.mkdir(parents=True, exist_ok=True)
    settings.data_path.mkdir(parents=True, exist_ok=True)
    return settings


settings = get_settings()
