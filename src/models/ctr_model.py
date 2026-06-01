"""Click-Through-Rate (CTR) prediction model (XGBoost regressor)."""

from __future__ import annotations

from typing import Any

from xgboost import XGBRegressor

from src.models.base_model import BaseModel


class CTRModel(BaseModel):
    """Predicts the expected click-through rate for a campaign."""

    name = "ctr"
    target_columns = ["ctr"]

    def _build_estimator(self) -> Any:
        return XGBRegressor(
            n_estimators=400,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            reg_lambda=1.0,
            objective="reg:squarederror",
            n_jobs=-1,
            random_state=42,
        )
