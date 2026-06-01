"""Tests for the advanced analytics module."""

from __future__ import annotations

from src.analytics import (
    campaign_health,
    executive_kpis,
    forecast_series,
    geo_performance,
    segment_audiences,
)


def test_executive_kpis(sample_df):
    k = executive_kpis(sample_df)
    assert k.total_campaigns == len(sample_df)
    assert k.total_spend > 0
    assert 0 <= k.avg_ctr <= 1
    assert k.best_platform != "-"
    assert len(k.by_platform) > 0


def test_executive_kpis_empty():
    import pandas as pd

    k = executive_kpis(pd.DataFrame())
    assert k.total_campaigns == 0


def test_campaign_health(sample_df):
    health = campaign_health(sample_df)
    assert 0 <= health["mean_health"] <= 100
    assert sum(health["distribution"].values()) == len(sample_df)
    assert len(health["records"]) == len(sample_df)


def test_geo_performance(sample_df):
    geo = geo_performance(sample_df)
    assert not geo.empty
    assert "iso3" in geo.columns
    assert geo["campaigns"].sum() == len(sample_df)


def test_segmentation(sample_df):
    res = segment_audiences(sample_df, n_segments=4)
    assert res.n_segments == 4
    assert len(res.profiles) == 4
    assert sum(p["size"] for p in res.profiles) == len(sample_df)


def test_forecast_series_basic():
    fc = forecast_series([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], periods=5)
    assert len(fc.forecast) == 5
    assert len(fc.lower) == 5 and len(fc.upper) == 5
    assert all(u >= l for u, l in zip(fc.upper, fc.lower))


def test_forecast_short_series_naive():
    fc = forecast_series([5.0], periods=3)
    assert fc.method == "naive"
    assert fc.forecast == [5.0, 5.0, 5.0]


def test_simulator(trained_model_dir, sample_campaign):
    from src.analytics import WhatIfSimulator
    from src.service import MediaBuyingService

    service = MediaBuyingService(trained_model_dir).load()
    sim = WhatIfSimulator(service)
    points = sim.simulate(sample_campaign, {"budget": [100.0, 1000.0], "ad_type": ["Image", "Video"]})
    assert len(points) == 4
    assert all(0 <= p.score <= 100 for p in points)
