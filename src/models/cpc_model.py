"""Cost-Per-Click (CPC) prediction model (LightGBM regressor)."""

from __future__ import annotations

from typing import Any

from lightgbm import LGBMRegressor

from src.models.base_model import BaseModel


class CPCModel(BaseModel):
    """Predicts the expected cost per click for a campaign."""

    name = "cpc"
    target_columns = ["cpc"]

    def _build_estimator(self) -> Any:
        return LGBMRegressor(
            n_estimators=400,
            num_leaves=48,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            reg_lambda=1.0,
            n_jobs=-1,
            random_state=42,
            verbose=-1,
        )
