"""High-level application service.

Ties together the prediction pipeline, scoring system and recommendation engine
behind a single :meth:`analyze` call. This is the primary entry point used by
both the FastAPI app and the Streamlit dashboard, keeping orchestration logic
in one place.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.exceptions import MediaBuyingError
from src.inference.predictor import CampaignPredictor, PredictionResult
from src.logger import get_logger
from src.recommendation.recommender import Recommendation, RecommendationEngine
from src.recommendation.scorer import CampaignScore, CampaignScorer

logger = get_logger(__name__)


@dataclass
class CampaignAnalysis:
    """Full analysis bundle for a campaign brief."""

    prediction: PredictionResult
    score: CampaignScore
    recommendations: list[Recommendation]

    def to_dict(self) -> dict:
        return {
            "prediction": self.prediction.to_dict(),
            "score": self.score.to_dict(),
            "recommendations": [r.to_dict() for r in self.recommendations],
        }


class MediaBuyingService:
    """Singleton-style orchestrator for prediction + scoring + recommendations."""

    def __init__(self, model_dir: Path | str | None = None) -> None:
        self.predictor = CampaignPredictor(model_dir)
        self.scorer = CampaignScorer()
        self.recommender = RecommendationEngine()

    def load(self) -> "MediaBuyingService":
        """Load the underlying models (raises if artifacts are missing)."""
        self.predictor.load()
        return self

    @property
    def is_ready(self) -> bool:
        return self.predictor.is_ready

    def analyze(self, campaign: dict) -> CampaignAnalysis:
        """Run the full pipeline for a single campaign brief.

        Args:
            campaign: Mapping of feature name -> value.

        Returns:
            A :class:`CampaignAnalysis` with predictions, score and advice.

        Raises:
            MediaBuyingError: If any stage of the pipeline fails.
        """
        try:
            prediction = self.predictor.predict(campaign)
            score = self.scorer.score(prediction)
            recommendations = self.recommender.generate(campaign, prediction, score)
        except MediaBuyingError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise MediaBuyingError(f"Analysis failed: {exc}") from exc

        return CampaignAnalysis(
            prediction=prediction,
            score=score,
            recommendations=recommendations,
        )
