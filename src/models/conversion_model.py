"""Conversion prediction model (XGBoost count regressor)."""

from __future__ import annotations

from typing import Any

from xgboost import XGBRegressor

from src.models.base_model import BaseModel


class ConversionModel(BaseModel):
    """Predicts the expected number of conversions for a campaign."""

    name = "conversion"
    target_columns = ["conversions"]

    def _build_estimator(self) -> Any:
        # Poisson objective is well suited to non-negative count targets.
        return XGBRegressor(
            n_estimators=400,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="count:poisson",
            n_jobs=-1,
            random_state=42,
        )
