"""SHAP-based model explainability with a graceful fallback.

If the optional ``shap`` package is installed, true SHAP values are computed for
tree models (global summary + per-prediction local explanations). Otherwise the
explainer falls back to the estimator's built-in feature importances, mapping
one-hot-encoded columns back to the original campaign features so the output is
always human-readable.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from src.data.preprocessor import ensure_feature_frame
from src.data.schema import CATEGORICAL_FEATURES, FEATURE_COLUMNS
from src.logger import get_logger
from src.models.base_model import BaseModel

logger = get_logger(__name__)


def _shap_available() -> bool:
    try:
        import shap  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


@dataclass
class ShapExplanation:
    """A per-prediction explanation."""

    method: str                                  # "shap" or "feature_importance"
    base_value: float
    contributions: dict[str, float] = field(default_factory=dict)

    def top(self, n: int = 5) -> list[tuple[str, float]]:
        """Return the ``n`` features with the largest absolute contribution."""
        items = sorted(self.contributions.items(), key=lambda kv: abs(kv[1]), reverse=True)
        return items[:n]

    def to_dict(self) -> dict:
        return {
            "method": self.method,
            "base_value": self.base_value,
            "contributions": self.contributions,
            "top_features": [{"feature": f, "impact": v} for f, v in self.top()],
        }


class ModelExplainer:
    """Explain predictions of a trained :class:`BaseModel`."""

    def __init__(self, model: BaseModel) -> None:
        if not model.is_trained:
            raise ValueError("Model must be trained before it can be explained.")
        self.model = model
        self.pipeline = model.pipeline
        self.preprocessor = self.pipeline.named_steps["preprocessor"]
        self.estimator = self.pipeline.named_steps["estimator"]
        self._transformed_names = list(self.preprocessor.get_feature_names_out())

    # ------------------------------------------------------------------
    # Global importance
    # ------------------------------------------------------------------
    def global_importance(self) -> dict[str, float]:
        """Return normalised importance per *original* feature (sums to 1)."""
        raw = self._raw_feature_importances()
        grouped = self._group_to_original(raw)
        total = sum(grouped.values()) or 1.0
        return {k: round(v / total, 4) for k, v in grouped.items()}

    # ------------------------------------------------------------------
    # Local explanation
    # ------------------------------------------------------------------
    def explain(self, campaign: dict) -> ShapExplanation:
        """Explain a single campaign prediction."""
        X = ensure_feature_frame(campaign)
        if _shap_available():
            try:
                return self._explain_shap(X)
            except Exception as exc:  # noqa: BLE001
                logger.warning("SHAP failed (%s); using importance fallback.", exc)
        return self._explain_importance(X)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------
    def _explain_shap(self, X: pd.DataFrame) -> ShapExplanation:
        import shap

        transformed = self.preprocessor.transform(X)
        estimator = self._single_output_estimator()
        explainer = shap.TreeExplainer(estimator)
        shap_values = np.asarray(explainer.shap_values(transformed))
        if shap_values.ndim == 3:  # multi-output -> take first target
            shap_values = shap_values[0]
        contributions = dict(zip(self._transformed_names, shap_values[0]))
        grouped = self._group_to_original(contributions)
        base = float(np.ravel(explainer.expected_value)[0])
        return ShapExplanation(method="shap", base_value=round(base, 5),
                               contributions={k: round(v, 5) for k, v in grouped.items()})

    def _explain_importance(self, X: pd.DataFrame) -> ShapExplanation:
        importance = self.global_importance()
        # Local approximation: signed by whether the prediction is above the
        # model's typical output is not available without a background set, so we
        # report importance magnitude as the contribution (clearly labelled).
        pred = float(np.ravel(self.pipeline.predict(X))[0])
        return ShapExplanation(
            method="feature_importance",
            base_value=round(pred, 5),
            contributions={k: round(v, 5) for k, v in importance.items()},
        )

    def _raw_feature_importances(self) -> dict[str, float]:
        estimator = self._single_output_estimator()
        if not hasattr(estimator, "feature_importances_"):
            # Uniform fallback if the estimator exposes no importances.
            n = len(self._transformed_names)
            return {name: 1.0 / n for name in self._transformed_names}
        importances = np.asarray(estimator.feature_importances_, dtype=float)
        return dict(zip(self._transformed_names, importances))

    def _single_output_estimator(self):
        """Return an estimator exposing feature_importances_ / tree structure."""
        est = self.estimator
        if hasattr(est, "estimators_"):  # MultiOutputRegressor
            return est.estimators_[0]
        return est

    @staticmethod
    def _group_to_original(transformed: dict[str, float]) -> dict[str, float]:
        """Aggregate one-hot column values back to original feature names."""
        grouped: dict[str, float] = {c: 0.0 for c in FEATURE_COLUMNS}
        for name, value in transformed.items():
            original = None
            for cat in CATEGORICAL_FEATURES:
                if name == cat or name.startswith(f"{cat}_"):
                    original = cat
                    break
            if original is None:
                original = name if name in grouped else None
            if original is not None:
                grouped[original] += float(value)
        return grouped
