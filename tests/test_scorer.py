"""Tests for the campaign scoring system."""

from __future__ import annotations

from src.inference.predictor import EngagementForecast, PredictionResult
from src.recommendation.scorer import CampaignScorer, Rating


def _prediction(ctr, cpc, eng_total, conversions, clicks):
    return PredictionResult(
        ctr=ctr,
        cpc=cpc,
        engagement=EngagementForecast(likes=eng_total, comments=0, shares=0),
        conversions=conversions,
        estimated_clicks=clicks,
        estimated_impressions=clicks / max(ctr, 1e-4),
    )


def test_score_in_range(sample_prediction):
    result = CampaignScorer().score(sample_prediction)
    assert 0.0 <= result.score <= 100.0
    assert isinstance(result.rating, Rating)


def test_weights_sum_to_one():
    assert abs(sum(CampaignScorer.WEIGHTS.values()) - 1.0) < 1e-9


def test_excellent_campaign_scores_high():
    pred = _prediction(ctr=0.06, cpc=0.10, eng_total=600, conversions=40, clicks=800)
    result = CampaignScorer().score(pred)
    assert result.rating == Rating.EXCELLENT
    assert result.score >= 80


def test_weak_campaign_scores_low():
    pred = _prediction(ctr=0.002, cpc=5.0, eng_total=1, conversions=0, clicks=10)
    result = CampaignScorer().score(pred)
    assert result.rating == Rating.WEAK
    assert result.score < 40


def test_components_present():
    result = CampaignScorer().score(_prediction(0.03, 1.0, 200, 20, 500))
    assert set(result.components) == {"ctr", "cpc", "engagement", "conversion"}


def test_lower_cpc_scores_higher():
    cheap = CampaignScorer().score(_prediction(0.03, 0.2, 200, 20, 500))
    pricey = CampaignScorer().score(_prediction(0.03, 4.0, 200, 20, 500))
    assert cheap.components["cpc"] > pricey.components["cpc"]
