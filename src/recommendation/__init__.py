"""Campaign scoring and recommendation engine."""

from src.recommendation.recommender import Recommendation, RecommendationEngine
from src.recommendation.scorer import CampaignScore, CampaignScorer

__all__ = [
    "CampaignScorer",
    "CampaignScore",
    "RecommendationEngine",
    "Recommendation",
]
