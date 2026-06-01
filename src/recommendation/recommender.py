"""Rule-based recommendation engine.

Inspects the campaign brief together with its predicted performance and score
breakdown, then emits prioritised, actionable recommendations for the media
buyer (e.g. "switch to video", "narrow the audience", "shift posting time").

The rules are intentionally transparent and easy to extend: each rule is a
small method that returns an optional :class:`Recommendation`.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from src.inference.predictor import PredictionResult
from src.logger import get_logger
from src.recommendation.scorer import CampaignScore

logger = get_logger(__name__)


class Severity(str, Enum):
    """How strongly a recommendation should be acted upon."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class Recommendation:
    """A single actionable suggestion."""

    title: str
    detail: str
    severity: Severity
    category: str

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "detail": self.detail,
            "severity": self.severity.value,
            "category": self.category,
        }


class RecommendationEngine:
    """Generate prioritised recommendations from campaign + predictions."""

    # Thresholds used by the rules.
    LOW_CTR = 0.015
    HIGH_CPC = 2.0
    BROAD_AUDIENCE_AGE_SPAN = 35  # not directly available; use age heuristic
    LOW_ENGAGEMENT_COMPONENT = 40.0
    LOW_CONVERSION_COMPONENT = 40.0
    OFF_PEAK_HOURS = set(range(0, 7))  # midnight–6am
    SMALL_BUDGET = 50.0

    def generate(
        self,
        campaign: dict,
        prediction: PredictionResult,
        score: CampaignScore,
    ) -> list[Recommendation]:
        """Return a severity-sorted list of recommendations.

        Args:
            campaign: The original campaign brief.
            prediction: Model predictions for the campaign.
            score: The computed campaign score and component breakdown.
        """
        rules = [
            self._rule_low_ctr,
            self._rule_creative_format,
            self._rule_high_cpc,
            self._rule_posting_time,
            self._rule_budget,
            self._rule_broad_audience,
            self._rule_low_engagement,
            self._rule_low_conversion,
            self._rule_objective_alignment,
        ]
        recs: list[Recommendation] = []
        for rule in rules:
            rec = rule(campaign, prediction, score)
            if rec is not None:
                recs.append(rec)

        if not recs:
            recs.append(
                Recommendation(
                    title="Campaign looks well-optimised",
                    detail="Predicted performance is strong across all metrics. "
                    "Consider scaling the budget gradually while monitoring CPC.",
                    severity=Severity.LOW,
                    category="general",
                )
            )

        order = {Severity.HIGH: 0, Severity.MEDIUM: 1, Severity.LOW: 2}
        recs.sort(key=lambda r: order[r.severity])
        logger.debug("Generated %s recommendations", len(recs))
        return recs

    # ------------------------------------------------------------------
    # Individual rules (return None when not applicable)
    # ------------------------------------------------------------------
    def _rule_low_ctr(self, campaign, prediction, score) -> Recommendation | None:
        if prediction.ctr < self.LOW_CTR:
            return Recommendation(
                title="Low predicted CTR",
                detail=f"Predicted CTR is {prediction.ctr:.2%}, below the "
                f"{self.LOW_CTR:.1%} benchmark. Refresh the creative, sharpen "
                "the headline, and tighten audience targeting.",
                severity=Severity.HIGH,
                category="ctr",
            )
        return None

    def _rule_creative_format(self, campaign, prediction, score) -> Recommendation | None:
        ad_type = str(campaign.get("ad_type", "")).lower()
        if ad_type in {"image", "text"} and prediction.ctr < 0.03:
            return Recommendation(
                title="Use video instead of image",
                detail="Static creative is underperforming. Video and carousel "
                "formats typically lift CTR by 20–40% on this platform.",
                severity=Severity.MEDIUM,
                category="creative",
            )
        return None

    def _rule_high_cpc(self, campaign, prediction, score) -> Recommendation | None:
        if prediction.cpc > self.HIGH_CPC:
            return Recommendation(
                title="High predicted CPC",
                detail=f"Predicted CPC is ${prediction.cpc:.2f}. Improve ad "
                "relevance, test cheaper placements, or broaden bidding to "
                "lower acquisition cost.",
                severity=Severity.HIGH,
                category="cpc",
            )
        return None

    def _rule_posting_time(self, campaign, prediction, score) -> Recommendation | None:
        hour = int(campaign.get("hour", 12))
        if hour in self.OFF_PEAK_HOURS:
            return Recommendation(
                title="Change posting time",
                detail=f"Scheduled at {hour:02d}:00 (off-peak). Shift delivery to "
                "12:00–14:00 or 19:00–21:00 when engagement typically peaks.",
                severity=Severity.MEDIUM,
                category="scheduling",
            )
        return None

    def _rule_budget(self, campaign, prediction, score) -> Recommendation | None:
        budget = float(campaign.get("budget", 0.0))
        if budget < self.SMALL_BUDGET:
            return Recommendation(
                title="Increase budget",
                detail=f"Budget of ${budget:.0f} is low and may not exit the "
                "learning phase. Raise it to at least $50–100/day for stable "
                "delivery and reliable optimisation.",
                severity=Severity.MEDIUM,
                category="budget",
            )
        return None

    def _rule_broad_audience(self, campaign, prediction, score) -> Recommendation | None:
        # Heuristic: "All" genders + broad objective + weak CTR => too broad.
        gender = str(campaign.get("gender", "")).lower()
        if gender == "all" and prediction.ctr < self.LOW_CTR:
            return Recommendation(
                title="Audience too broad",
                detail="Targeting all genders with weak CTR suggests the "
                "audience is too broad. Segment by gender/interest and run "
                "tailored creative per segment.",
                severity=Severity.MEDIUM,
                category="targeting",
            )
        return None

    def _rule_low_engagement(self, campaign, prediction, score) -> Recommendation | None:
        if score.components.get("engagement", 100) < self.LOW_ENGAGEMENT_COMPONENT:
            return Recommendation(
                title="Boost engagement",
                detail="Predicted engagement is low. Add a clear call-to-action, "
                "use interactive formats (polls/stories), and post when your "
                "audience is most active.",
                severity=Severity.LOW,
                category="engagement",
            )
        return None

    def _rule_low_conversion(self, campaign, prediction, score) -> Recommendation | None:
        if score.components.get("conversion", 100) < self.LOW_CONVERSION_COMPONENT:
            return Recommendation(
                title="Improve conversion path",
                detail="Few conversions expected. Optimise the landing page, "
                "reduce form friction, and align the offer with the ad message.",
                severity=Severity.MEDIUM,
                category="conversion",
            )
        return None

    def _rule_objective_alignment(self, campaign, prediction, score) -> Recommendation | None:
        objective = str(campaign.get("objective", "")).lower()
        ad_type = str(campaign.get("ad_type", "")).lower()
        if objective in {"sales", "leads"} and ad_type == "story":
            return Recommendation(
                title="Align creative with objective",
                detail="Story creative favours awareness over conversions. For "
                "sales/leads objectives, prefer carousel or video with a strong "
                "direct-response CTA.",
                severity=Severity.LOW,
                category="strategy",
            )
        return None
