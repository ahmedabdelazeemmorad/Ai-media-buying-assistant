"""Tests for the recommendation engine."""

from __future__ import annotations

from src.inference.predictor import EngagementForecast, PredictionResult
from src.recommendation.recommender import RecommendationEngine, Severity
from src.recommendation.scorer import CampaignScorer


def _analyze(campaign, prediction):
    score = CampaignScorer().score(prediction)
    recs = RecommendationEngine().generate(campaign, prediction, score)
    return recs


def test_low_ctr_triggers_high_severity(sample_campaign):
    pred = PredictionResult(
        ctr=0.005, cpc=0.5,
        engagement=EngagementForecast(10, 1, 1),
        conversions=1, estimated_clicks=100, estimated_impressions=20_000,
    )
    recs = _analyze(sample_campaign, pred)
    titles = [r.title for r in recs]
    assert any("Low predicted CTR" in t for t in titles)
    assert recs[0].severity == Severity.HIGH  # sorted high-first


def test_high_cpc_triggers_recommendation(sample_campaign):
    pred = PredictionResult(
        ctr=0.03, cpc=3.5,
        engagement=EngagementForecast(200, 20, 10),
        conversions=20, estimated_clicks=150, estimated_impressions=5_000,
    )
    recs = _analyze(sample_campaign, pred)
    assert any(r.category == "cpc" for r in recs)


def test_off_peak_hour_recommends_time_change(sample_prediction):
    campaign = {
        "platform": "Instagram", "budget": 500.0, "objective": "Sales",
        "audience_age": 28, "gender": "All", "location": "US",
        "ad_type": "Video", "industry": "E-commerce", "day": "Monday", "hour": 3,
    }
    recs = _analyze(campaign, sample_prediction)
    assert any(r.category == "scheduling" for r in recs)


def test_small_budget_recommends_increase(sample_prediction):
    campaign = {
        "platform": "Instagram", "budget": 20.0, "objective": "Sales",
        "audience_age": 28, "gender": "All", "location": "US",
        "ad_type": "Video", "industry": "E-commerce", "day": "Monday", "hour": 20,
    }
    recs = _analyze(campaign, sample_prediction)
    assert any(r.category == "budget" for r in recs)


def test_strong_campaign_returns_positive_message(sample_campaign):
    pred = PredictionResult(
        ctr=0.08, cpc=0.2,
        engagement=EngagementForecast(800, 80, 40),
        conversions=60, estimated_clicks=900, estimated_impressions=11_000,
    )
    recs = _analyze(sample_campaign, pred)
    assert len(recs) >= 1
    # No HIGH-severity issues for a strong campaign.
    assert all(r.severity != Severity.HIGH for r in recs)
