"""Advanced analytics: KPIs, health, forecasting, segmentation, geo, what-if."""

from src.analytics.forecasting import forecast_series
from src.analytics.geo import geo_performance
from src.analytics.kpis import campaign_health, executive_kpis
from src.analytics.segmentation import segment_audiences
from src.analytics.simulator import WhatIfSimulator

__all__ = [
    "executive_kpis",
    "campaign_health",
    "forecast_series",
    "geo_performance",
    "segment_audiences",
    "WhatIfSimulator",
]
