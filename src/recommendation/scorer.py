"""Campaign scoring system.

Converts raw model predictions (CTR, CPC, engagement, conversions) into a
single, interpretable 0-100 quality score plus a categorical rating. Each
sub-metric is normalised against industry-style benchmarks, weighted, and
combined. Scoring is deterministic and fully explainable via the returned
per-component breakdown.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from src.inference.predictor import PredictionResult
from src.logger import get_logger

logger = get_logger(__name__)


class Rating(str, Enum):
    """Categorical campaign rating derived from the numeric score."""

    EXCELLENT = "Excellent"
    GOOD = "Good"
    AVERAGE = "Average"
    WEAK = "Weak"


@dataclass
class CampaignScore:
    """Result of scoring a campaign."""

    score: float
    rating: Rating
    components: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "score": self.score,
            "rating": self.rating.value,
            "components": self.components,
        }


class CampaignScorer:
    """Compute a weighted 0-100 score from campaign predictions.

    Benchmarks define the value at which each sub-metric earns full marks; the
    weights (summing to 1.0) set each metric's contribution to the final score.
    """

    #: Component weights — must sum to 1.0.
    WEIGHTS: dict[str, float] = {
        "ctr": 0.35,
        "cpc": 0.25,
        "engagement": 0.20,
        "conversion": 0.20,
    }

    #: "Full marks" benchmarks for normalisation.
    CTR_BENCHMARK = 0.05          # 5% CTR -> excellent
    CPC_BEST = 0.10               # $0.10 CPC -> 100
    CPC_WORST = 5.00              # $5.00 CPC -> 0
    ENGAGEMENT_PER_CLICK = 0.6    # likes+comments+shares per click for full marks
    CONVERSION_RATE_BENCHMARK = 0.05  # 5% conversion rate -> excellent

    def score(self, prediction: PredictionResult) -> CampaignScore:
        """Score a prediction and return the value + rating + breakdown."""
        ctr_score = self._ctr_score(prediction.ctr)
        cpc_score = self._cpc_score(prediction.cpc)
        eng_score = self._engagement_score(prediction)
        conv_score = self._conversion_score(prediction)

        components = {
            "ctr": round(ctr_score, 1),
            "cpc": round(cpc_score, 1),
            "engagement": round(eng_score, 1),
            "conversion": round(conv_score, 1),
        }
        total = (
            self.WEIGHTS["ctr"] * ctr_score
            + self.WEIGHTS["cpc"] * cpc_score
            + self.WEIGHTS["engagement"] * eng_score
            + self.WEIGHTS["conversion"] * conv_score
        )
        total = round(max(0.0, min(100.0, total)), 1)
        rating = self._classify(total)
        logger.debug("Scored campaign: %.1f (%s) %s", total, rating, components)
        return CampaignScore(score=total, rating=rating, components=components)

    # ------------------------------------------------------------------
    # Per-component normalisation (each returns 0-100)
    # ------------------------------------------------------------------
    def _ctr_score(self, ctr: float) -> float:
        return min(100.0, (ctr / self.CTR_BENCHMARK) * 100.0)

    def _cpc_score(self, cpc: float) -> float:
        # Lower CPC is better -> invert and clamp into the [best, worst] range.
        if cpc <= self.CPC_BEST:
            return 100.0
        if cpc >= self.CPC_WORST:
            return 0.0
        span = self.CPC_WORST - self.CPC_BEST
        return (1 - (cpc - self.CPC_BEST) / span) * 100.0

    def _engagement_score(self, prediction: PredictionResult) -> float:
        clicks = max(prediction.estimated_clicks, 1.0)
        per_click = prediction.engagement.total / clicks
        return min(100.0, (per_click / self.ENGAGEMENT_PER_CLICK) * 100.0)

    def _conversion_score(self, prediction: PredictionResult) -> float:
        clicks = max(prediction.estimated_clicks, 1.0)
        conv_rate = prediction.conversions / clicks
        return min(100.0, (conv_rate / self.CONVERSION_RATE_BENCHMARK) * 100.0)

    @staticmethod
    def _classify(score: float) -> Rating:
        if score >= 80:
            return Rating.EXCELLENT
        if score >= 60:
            return Rating.GOOD
        if score >= 40:
            return Rating.AVERAGE
        return Rating.WEAK
