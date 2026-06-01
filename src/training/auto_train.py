"""Automatic retraining from database-stored campaign data.

Reads the unified :class:`CampaignRecord` table into a DataFrame and reuses the
existing :class:`~src.training.train.TrainingPipeline` (MLflow + joblib). Falls
back to the synthetic generator when the table is empty/too small so the call
always yields trained models.
"""

from __future__ import annotations

from pathlib import Path

from src.config import settings
from src.data.schema import ALL_TARGET_COLUMNS, FEATURE_COLUMNS
from src.db.base import session_scope
from src.db.repository import load_campaign_dataframe
from src.exceptions import TrainingError
from src.logger import get_logger
from src.training.train import TrainingPipeline, TrainingResult

logger = get_logger(__name__)

_MIN_ROWS_TO_TRAIN = 200


def retrain_from_db(model_dir: Path | str | None = None) -> list[TrainingResult]:
    """Retrain all models from data currently stored in the database.

    Returns:
        A list of :class:`TrainingResult` (one per model).

    Raises:
        TrainingError: If training fails.
    """
    model_dir = Path(model_dir) if model_dir else settings.model_path

    with session_scope() as session:
        df = load_campaign_dataframe(session)

    needed = set(FEATURE_COLUMNS) | set(ALL_TARGET_COLUMNS)
    if len(df) < _MIN_ROWS_TO_TRAIN or not needed.issubset(df.columns):
        logger.warning(
            "DB has %s usable rows (< %s) — falling back to synthetic dataset.",
            len(df), _MIN_ROWS_TO_TRAIN,
        )
        # Persist a synthetic dataset and let the pipeline train on it.
        data_path = settings.data_path / "campaigns.csv"
        pipeline = TrainingPipeline(data_path=data_path, model_dir=model_dir)
        return pipeline.run()

    logger.info("Retraining from %s DB rows", len(df))
    data_path = settings.data_path / "campaigns_from_db.csv"
    df[FEATURE_COLUMNS + ALL_TARGET_COLUMNS].to_csv(data_path, index=False)

    try:
        pipeline = TrainingPipeline(data_path=data_path, model_dir=model_dir)
        return pipeline.run()
    except Exception as exc:  # noqa: BLE001
        raise TrainingError(f"Auto-training from DB failed: {exc}") from exc


if __name__ == "__main__":
    results = retrain_from_db()
    for r in results:
        logger.info("RETRAINED %s -> %s | %s", r.model_name, r.artifact_path, r.metrics)
