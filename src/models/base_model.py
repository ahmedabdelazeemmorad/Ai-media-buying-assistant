"""Abstract base class for all campaign-performance models.

Each concrete model wraps a scikit-learn :class:`~sklearn.pipeline.Pipeline`
combining the shared feature preprocessor with a gradient-boosted estimator.
Embedding the preprocessor in the pipeline means a single ``joblib`` artifact
fully captures everything needed for inference.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline

from src.data.preprocessor import build_preprocessor, ensure_feature_frame
from src.exceptions import ModelLoadError, ModelNotTrainedError
from src.logger import get_logger

logger = get_logger(__name__)


class BaseModel(ABC):
    """Common training/prediction/persistence logic for all models.

    Subclasses implement :meth:`_build_estimator` (the regressor) and declare
    :attr:`name` and :attr:`target_columns`.
    """

    #: Human-readable model name; also used for the artifact filename.
    name: str = "base"
    #: Target column(s) this model predicts.
    target_columns: list[str] = []

    def __init__(self) -> None:
        self.pipeline: Pipeline | None = None
        self.metrics: dict[str, float] = {}

    # ------------------------------------------------------------------
    # Abstract / overridable
    # ------------------------------------------------------------------
    @abstractmethod
    def _build_estimator(self) -> Any:
        """Return an unfitted scikit-learn-compatible regressor."""

    def _build_pipeline(self) -> Pipeline:
        """Compose the preprocessor and estimator into a single pipeline."""
        return Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("estimator", self._build_estimator()),
            ]
        )

    # ------------------------------------------------------------------
    # Training & evaluation
    # ------------------------------------------------------------------
    def train(self, X: pd.DataFrame, y: pd.DataFrame | pd.Series) -> None:
        """Fit the pipeline on training features ``X`` and targets ``y``."""
        logger.info("[%s] Training on %s rows", self.name, len(X))
        self.pipeline = self._build_pipeline()
        target = self._prepare_target(y)
        self.pipeline.fit(X, target)
        logger.info("[%s] Training complete", self.name)

    def evaluate(self, X: pd.DataFrame, y: pd.DataFrame | pd.Series) -> dict[str, float]:
        """Compute regression metrics on a held-out set.

        Returns:
            Mapping of metric name -> value (MAE, RMSE, R²), averaged across
            targets for multi-output models.
        """
        self._check_trained()
        y_true = np.asarray(self._prepare_target(y))
        y_pred = np.asarray(self.pipeline.predict(X))  # type: ignore[union-attr]

        mae = float(mean_absolute_error(y_true, y_pred))
        rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
        r2 = float(r2_score(y_true, y_pred))

        self.metrics = {"mae": mae, "rmse": rmse, "r2": r2}
        logger.info(
            "[%s] Eval — MAE=%.4f RMSE=%.4f R2=%.4f", self.name, mae, rmse, r2
        )
        return self.metrics

    # ------------------------------------------------------------------
    # Inference
    # ------------------------------------------------------------------
    def predict(self, data: pd.DataFrame | dict) -> np.ndarray:
        """Predict targets for one or many campaigns.

        Args:
            data: A single record (``dict``) or a feature DataFrame.

        Returns:
            A 2-D array of shape ``(n_samples, n_targets)`` with predictions
            clipped to be non-negative.
        """
        self._check_trained()
        X = ensure_feature_frame(data)
        preds = np.asarray(self.pipeline.predict(X))  # type: ignore[union-attr]
        if preds.ndim == 1:
            preds = preds.reshape(-1, 1)
        return np.clip(preds, a_min=0.0, a_max=None)

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    def save(self, directory: Path | str) -> Path:
        """Persist the trained pipeline to ``directory`` via joblib."""
        self._check_trained()
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{self.name}_model.joblib"
        joblib.dump(
            {"pipeline": self.pipeline, "metrics": self.metrics,
             "target_columns": self.target_columns},
            path,
        )
        logger.info("[%s] Saved model to %s", self.name, path)
        return path

    @classmethod
    def load(cls, directory: Path | str) -> "BaseModel":
        """Load a previously saved model of this class from ``directory``."""
        directory = Path(directory)
        instance = cls()
        path = directory / f"{instance.name}_model.joblib"
        if not path.exists():
            raise ModelLoadError(f"No saved model at {path}")
        try:
            payload = joblib.load(path)
        except Exception as exc:  # noqa: BLE001
            raise ModelLoadError(f"Failed to load model {path}: {exc}") from exc
        instance.pipeline = payload["pipeline"]
        instance.metrics = payload.get("metrics", {})
        logger.info("[%s] Loaded model from %s", instance.name, path)
        return instance

    @property
    def is_trained(self) -> bool:
        """Whether the model has a fitted pipeline ready for inference."""
        return self.pipeline is not None

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _prepare_target(self, y: pd.DataFrame | pd.Series) -> Any:
        """Select this model's target column(s) from ``y``."""
        if isinstance(y, pd.DataFrame):
            cols = [c for c in self.target_columns if c in y.columns]
            selected = y[cols] if cols else y
            # Single-target models train on a 1-D vector.
            return selected.iloc[:, 0] if selected.shape[1] == 1 else selected
        return y

    def _check_trained(self) -> None:
        if not self.is_trained:
            raise ModelNotTrainedError(
                f"[{self.name}] Model is not trained. Call train() or load()."
            )
