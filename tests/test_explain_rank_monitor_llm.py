"""Tests for explainability, ranking, monitoring and the LLM fallback."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.explain import ModelExplainer
from src.models import CTRModel
from src.monitoring.monitor import population_stability_index, psi_status


# ---- Explainability ----
def test_global_importance_sums_to_one(trained_model_dir):
    model = CTRModel.load(trained_model_dir)
    gi = ModelExplainer(model).global_importance()
    # Values are rounded to 4 dp, so allow a small rounding tolerance.
    assert abs(sum(gi.values()) - 1.0) < 1e-3
    assert set(gi).issuperset({"platform", "budget", "ad_type"})


def test_local_explanation(trained_model_dir, sample_campaign):
    model = CTRModel.load(trained_model_dir)
    exp = ModelExplainer(model).explain(sample_campaign)
    assert exp.method in {"shap", "feature_importance"}
    assert len(exp.contributions) > 0
    assert len(exp.top(3)) == 3


# ---- Ranking ----
def test_ranking_orders_by_score(trained_model_dir):
    from src.ranking import CampaignRankingEngine
    from src.ranking.engine import RankingObjective
    from src.service import MediaBuyingService

    service = MediaBuyingService(trained_model_dir).load()
    base = dict(platform="Instagram", budget=500.0, objective="Sales", audience_age=28,
                gender="All", location="US", ad_type="Video", industry="E-commerce",
                day="Saturday", hour=20)
    weak = {**base, "platform": "LinkedIn", "ad_type": "Text", "hour": 3}
    ranked = CampaignRankingEngine(service).rank([weak, base], objective=RankingObjective.SCORE)
    assert ranked[0].rank == 1
    assert ranked[0].score >= ranked[1].score


# ---- Monitoring ----
def test_psi_zero_for_identical():
    x = np.random.RandomState(0).normal(size=1000)
    assert population_stability_index(x, x) < 1e-6
    assert psi_status(0.0) == "ok"


def test_psi_detects_shift():
    rng = np.random.RandomState(0)
    ref = rng.normal(0, 1, 2000)
    cur = rng.normal(3, 1, 2000)  # large mean shift
    psi = population_stability_index(ref, cur)
    assert psi > 0.25
    assert psi_status(psi) == "alert"


def test_monitor_drift_report(sample_df):
    from src.monitoring import ModelMonitor

    report = ModelMonitor(persist=False).compute_drift(sample_df, sample_df)
    assert report.overall_status == "ok"
    assert set(report.feature_psi).issuperset({"budget", "hour"})


# ---- LLM fallback ----
def test_llm_fallback_chat():
    from src.llm import LLMEngine

    engine = LLMEngine()
    # No API key in tests -> offline fallback.
    assert engine.is_live is False
    answer = engine.chat("How can I improve my CTR?")
    assert "CTR" in answer or "ctr" in answer.lower()


def test_llm_fallback_insights(trained_model_dir, sample_campaign):
    from src.llm import LLMEngine
    from src.service import MediaBuyingService

    service = MediaBuyingService(trained_model_dir).load()
    analysis = service.analyze(sample_campaign)
    text = LLMEngine().generate_insights(sample_campaign, analysis, None)
    assert "score" in text.lower()
