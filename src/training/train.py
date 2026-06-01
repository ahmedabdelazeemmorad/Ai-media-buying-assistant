"""End-to-end training pipeline.

Loads (or generates) the campaign dataset, trains the four performance models
(CTR, CPC, engagement, conversion), evaluates them on a hold-out split, logs
parameters/metrics/artifacts to MLflow, and persists each model with joblib.

Run as a module::

    python -m src.training.train --rows 20000
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path

import mlflow
import pandas as pd
from sklearn.model_selection import train_test_split

from src.config import settings
from src.data.data_loader import DataLoader
from src.data.schema import ALL_TARGET_COLUMNS, FEATURE_COLUMNS
from src.exceptions import TrainingError
from src.logger import get_logger
from src.models import ConversionModel, CPCModel, CTRModel, EngagementModel
from src.models.base_model import BaseModel

logger = get_logger(__name__)

#: The full registry of models trained by the pipeline.
MODEL_REGISTRY: list[type[BaseModel]] = [
    CTRModel,
    CPCModel,
    EngagementModel,
    ConversionModel,
]


@dataclass
class TrainingResult:
    """Summary of a single training run."""

    model_name: str
    artifact_path: Path
    metrics: dict[str, float] = field(default_factory=dict)


class TrainingPipeline:
    """Orchestrates dataset preparation, model training and persistence."""

    def __init__(
        self,
        data_path: Path | str | None = None,
        model_dir: Path | str | None = None,
        test_size: float = 0.2,
        random_state: int = 42,
    ) -> None:
        self.loader = DataLoader(data_path)
        self.model_dir = Path(model_dir) if model_dir else settings.model_path
        self.test_size = test_size
        self.random_state = random_state

    def run(self, n_rows: int | None = None) -> list[TrainingResult]:
        """Execute the full training pipeline.

        Args:
            n_rows: If provided and no dataset exists, the number of synthetic
                rows to generate (handled implicitly by the loader/generator).

        Returns:
            A list of :class:`TrainingResult` objects, one per model.

        Raises:
            TrainingError: If any model fails to train or persist.
        """
        logger.info("Starting training pipeline")
        df = self.loader.load(generate_if_missing=True)
        X_train, X_test, y_train, y_test = self._split(df)

        mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
        mlflow.set_experiment(settings.mlflow_experiment_name)

        results: list[TrainingResult] = []
        for model_cls in MODEL_REGISTRY:
            try:
                results.append(
                    self._train_one(model_cls, X_train, X_test, y_train, y_test)
                )
            except Exception as exc:  # noqa: BLE001
                raise TrainingError(
                    f"Training failed for {model_cls.__name__}: {exc}"
                ) from exc

        logger.info("Training pipeline complete: %s models trained", len(results))
        return results

    # ------------------------------------------------------------------
    def _split(self, df: pd.DataFrame):
        X = df[FEATURE_COLUMNS]
        y = df[ALL_TARGET_COLUMNS]
        return train_test_split(
            X, y, test_size=self.test_size, random_state=self.random_state
        )

    def _train_one(
        self,
        model_cls: type[BaseModel],
        X_train: pd.DataFrame,
        X_test: pd.DataFrame,
        y_train: pd.DataFrame,
        y_test: pd.DataFrame,
    ) -> TrainingResult:
        model = model_cls()
        with mlflow.start_run(run_name=f"{model.name}_model"):
            mlflow.log_params(
                {
                    "model_name": model.name,
                    "model_class": model_cls.__name__,
                    "targets": ",".join(model.target_columns),
                    "n_train": len(X_train),
                    "n_test": len(X_test),
                }
            )

            model.train(X_train, y_train)
            metrics = model.evaluate(X_test, y_test)
            mlflow.log_metrics(metrics)

            artifact_path = model.save(self.model_dir)
            mlflow.log_artifact(str(artifact_path), artifact_path="models")

            logger.info("[%s] metrics=%s artifact=%s", model.name, metrics, artifact_path)
            return TrainingResult(
                model_name=model.name,
                artifact_path=artifact_path,
                metrics=metrics,
            )


def main() -> None:
    """CLI entry point for the training pipeline."""
    parser = argparse.ArgumentParser(description="Train campaign performance models")
    parser.add_argument(
        "--rows", type=int, default=20_000,
        help="Synthetic rows to generate if no dataset exists.",
    )
    parser.add_argument("--data-path", type=str, default=None)
    parser.add_argument("--model-dir", type=str, default=None)
    args = parser.parse_args()

    # Pre-generate the dataset at the requested size if it doesn't exist yet.
    loader = DataLoader(args.data_path)
    if not loader.data_path.exists():
        from src.data.data_generator import generate_campaign_data

        loader.data_path.parent.mkdir(parents=True, exist_ok=True)
        generate_campaign_data(n_rows=args.rows).to_csv(loader.data_path, index=False)

    pipeline = TrainingPipeline(data_path=args.data_path, model_dir=args.model_dir)
    results = pipeline.run()
    for r in results:
        logger.info("TRAINED %s -> %s | %s", r.model_name, r.artifact_path, r.metrics)


if __name__ == "__main__":
    main()
