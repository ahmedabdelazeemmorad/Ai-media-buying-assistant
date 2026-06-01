"""Campaign ranking engine.

Scores and ranks a set of campaign briefs using the prediction pipeline + the
scoring system, then orders them. Supports a configurable objective so buyers
can rank by overall score, lowest CPC, highest conversions, etc.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from src.logger import get_logger
from src.service import MediaBuyingService

logger = get_logger(__name__)


class RankingObjective(str, Enum):
    """What to optimise the ranking for."""

    SCORE = "score"
    CTR = "ctr"
    LOW_CPC = "low_cpc"
    CONVERSIONS = "conversions"
    ENGAGEMENT = "engagement"


@dataclass
class RankedCampaign:
    """A campaign with its analysis and rank position."""

    rank: int
    campaign: dict
    score: float
    rating: str
    ctr: float
    cpc: float
    conversions: int
    engagement_total: int

    def to_dict(self) -> dict:
        return {
            "rank": self.rank,
            "campaign": self.campaign,
            "score": self.score,
            "rating": self.rating,
            "ctr": self.ctr,
            "cpc": self.cpc,
            "conversions": self.conversions,
            "engagement_total": self.engagement_total,
        }


class CampaignRankingEngine:
    """Rank multiple campaigns by a chosen objective."""

    def __init__(self, service: MediaBuyingService) -> None:
        if not service.is_ready:
            raise ValueError("Service must be loaded before ranking.")
        self.service = service

    def rank(
        self,
        campaigns: list[dict],
        objective: RankingObjective = RankingObjective.SCORE,
    ) -> list[RankedCampaign]:
        """Analyse and rank campaigns; best campaign is rank 1."""
        scored: list[RankedCampaign] = []
        for campaign in campaigns:
            analysis = self.service.analyze(campaign)
            pred = analysis.prediction
            scored.append(
                RankedCampaign(
                    rank=0,
                    campaign=campaign,
                    score=analysis.score.score,
                    rating=analysis.score.rating.value,
                    ctr=pred.ctr,
                    cpc=pred.cpc,
                    conversions=pred.conversions,
                    engagement_total=pred.engagement.total,
                )
            )

        key, reverse = self._sort_key(objective)
        scored.sort(key=key, reverse=reverse)
        for i, item in enumerate(scored, start=1):
            item.rank = i
        logger.info("Ranked %s campaigns by %s", len(scored), objective.value)
        return scored

    @staticmethod
    def _sort_key(objective: RankingObjective):
        """Return (key_fn, reverse) for the given objective."""
        mapping = {
            RankingObjective.SCORE: (lambda c: c.score, True),
            RankingObjective.CTR: (lambda c: c.ctr, True),
            RankingObjective.LOW_CPC: (lambda c: c.cpc, False),
            RankingObjective.CONVERSIONS: (lambda c: c.conversions, True),
            RankingObjective.ENGAGEMENT: (lambda c: c.engagement_total, True),
        }
        return mapping[objective]
