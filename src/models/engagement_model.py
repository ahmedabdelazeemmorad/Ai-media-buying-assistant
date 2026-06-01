"""Engagement prediction model — multi-output (likes, comments, shares)."""

from __future__ import annotations

from typing import Any

from lightgbm import LGBMRegressor
from sklearn.multioutput import MultiOutputRegressor

from src.models.base_model import BaseModel


class EngagementModel(BaseModel):
    """Predicts likes, comments and shares as a single multi-output model."""

    name = "engagement"
    target_columns = ["likes", "comments", "shares"]

    def _build_estimator(self) -> Any:
        base = LGBMRegressor(
            n_estimators=350,
            num_leaves=48,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            n_jobs=-1,
            random_state=42,
            verbose=-1,
        )
        return MultiOutputRegressor(base)
