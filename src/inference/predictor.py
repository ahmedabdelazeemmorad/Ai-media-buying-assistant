"""Unified prediction pipeline.

Loads all four trained models once and exposes a single :meth:`predict` method
that returns a structured :class:`PredictionResult` combining CTR, CPC,
engagement and conversion forecasts for a campaign brief.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

from src.config import settings
from src.exceptions import ModelLoadError, PredictionError
from src.logger import get_logger
from src.models import ConversionModel, CPCModel, CTRModel, EngagementModel

logger = get_logger(__name__)


@dataclass
class EngagementForecast:
    """Predicted engagement counts."""

    likes: int
    comments: int
    shares: int

    @property
    def total(self) -> int:
        return self.likes + self.comments + self.shares


@dataclass
class PredictionResult:
    """Structured output of the prediction pipeline for one campaign."""

    ctr: float
    cpc: float
    engagement: EngagementForecast
    conversions: int
    estimated_clicks: float = 0.0
    estimated_impressions: float = 0.0

    def to_dict(self) -> dict:
        data = asdict(self)
        # Expose the engagement total so API/UI consumers don't recompute it.
        data["engagement"]["total"] = self.engagement.total
        return data


class CampaignPredictor:
    """Loads trained models and produces combined campaign predictions."""

    def __init__(self, model_dir: Path | str | None = None) -> None:
        self.model_dir = Path(model_dir) if model_dir else settings.model_path
        self._loaded = False
        self.ctr_model: CTRModel | None = None
        self.cpc_model: CPCModel | None = None
        self.engagement_model: EngagementModel | None = None
        self.conversion_model: ConversionModel | None = None

    def load(self) -> "CampaignPredictor":
        """Load all model artifacts from :attr:`model_dir`.

        Raises:
            ModelLoadError: If any required artifact is missing.
        """
        logger.info("Loading models from %s", self.model_dir)
        try:
            self.ctr_model = CTRModel.load(self.model_dir)
            self.cpc_model = CPCModel.load(self.model_dir)
            self.engagement_model = EngagementModel.load(self.model_dir)
            self.conversion_model = ConversionModel.load(self.model_dir)
        except ModelLoadError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise ModelLoadError(f"Failed to load models: {exc}") from exc
        self._loaded = True
        logger.info("All models loaded successfully")
        return self

    @property
    def is_ready(self) -> bool:
        return self._loaded

    def predict(self, campaign: dict) -> PredictionResult:
        """Predict full performance for a single campaign brief.

        Args:
            campaign: Mapping of feature name -> value (see schema).

        Returns:
            A :class:`PredictionResult`.

        Raises:
            ModelLoadError: If models have not been loaded.
            PredictionError: If inference fails.
        """
        if not self._loaded:
            raise ModelLoadError("Models not loaded. Call load() first.")

        try:
            ctr = float(self.ctr_model.predict(campaign)[0, 0])  # type: ignore[union-attr]
            cpc = float(self.cpc_model.predict(campaign)[0, 0])  # type: ignore[union-attr]
            eng = self.engagement_model.predict(campaign)[0]  # type: ignore[union-attr]
            conversions = int(round(float(self.conversion_model.predict(campaign)[0, 0])))  # type: ignore[union-attr]
        except Exception as exc:  # noqa: BLE001
            raise PredictionError(f"Prediction failed: {exc}") from exc

        budget = float(campaign.get("budget", 0.0))
        # Derived volume estimates from budget, CPC and CTR.
        estimated_clicks = budget / cpc if cpc > 0 else 0.0
        estimated_impressions = estimated_clicks / ctr if ctr > 0 else 0.0

        result = PredictionResult(
            ctr=round(ctr, 5),
            cpc=round(cpc, 3),
            engagement=EngagementForecast(
                likes=int(round(eng[0])),
                comments=int(round(eng[1])),
                shares=int(round(eng[2])),
            ),
            conversions=conversions,
            estimated_clicks=round(estimated_clicks, 1),
            estimated_impressions=round(estimated_impressions, 0),
        )
        logger.debug("Prediction: %s", result)
        return result
