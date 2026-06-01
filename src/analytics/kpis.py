"""Executive KPIs and aggregate campaign health.

Pure functions over a campaign DataFrame (the unified record shape). No model
required — these summarise *observed* performance for the executive dashboard
and the campaign health panel.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from src.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ExecutiveKPIs:
    """Top-line metrics for the executive dashboard."""

    total_campaigns: int = 0
    total_spend: float = 0.0
    avg_ctr: float = 0.0
    avg_cpc: float = 0.0
    total_conversions: int = 0
    total_engagement: int = 0
    est_clicks: float = 0.0
    avg_cpa: float = 0.0
    best_platform: str = "-"
    best_platform_conversions: int = 0
    by_platform: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return self.__dict__


def executive_kpis(df: pd.DataFrame) -> ExecutiveKPIs:
    """Compute executive KPIs from a campaign DataFrame."""
    if df.empty:
        return ExecutiveKPIs()

    total_spend = float(df["budget"].sum())
    total_conversions = int(df["conversions"].sum())
    total_engagement = int(df[["likes", "comments", "shares"]].sum().sum())
    # Estimated clicks ≈ spend / cpc (guard against zero CPC).
    cpc = df["cpc"].replace(0, np.nan)
    est_clicks = float((df["budget"] / cpc).replace([np.inf, -np.inf], np.nan).fillna(0).sum())

    by_platform_df = (
        df.groupby("platform")
        .agg(
            campaigns=("platform", "size"),
            spend=("budget", "sum"),
            conversions=("conversions", "sum"),
            avg_ctr=("ctr", "mean"),
            avg_cpc=("cpc", "mean"),
        )
        .reset_index()
        .sort_values("conversions", ascending=False)
    )
    best_row = by_platform_df.iloc[0] if not by_platform_df.empty else None

    return ExecutiveKPIs(
        total_campaigns=int(len(df)),
        total_spend=round(total_spend, 2),
        avg_ctr=round(float(df["ctr"].mean()), 5),
        avg_cpc=round(float(df["cpc"].mean()), 3),
        total_conversions=total_conversions,
        total_engagement=total_engagement,
        est_clicks=round(est_clicks, 0),
        avg_cpa=round(total_spend / total_conversions, 2) if total_conversions else 0.0,
        best_platform=str(best_row["platform"]) if best_row is not None else "-",
        best_platform_conversions=int(best_row["conversions"]) if best_row is not None else 0,
        by_platform=by_platform_df.round(4).to_dict(orient="records"),
    )


# Benchmarks reused for health scoring (mirror the scorer's philosophy).
_CTR_BENCHMARK = 0.05
_CPC_BEST, _CPC_WORST = 0.10, 5.0
_CONV_RATE_BENCHMARK = 0.05


def _row_health(row: pd.Series) -> float:
    ctr_score = min(100.0, (row["ctr"] / _CTR_BENCHMARK) * 100.0)
    if row["cpc"] <= _CPC_BEST:
        cpc_score = 100.0
    elif row["cpc"] >= _CPC_WORST:
        cpc_score = 0.0
    else:
        cpc_score = (1 - (row["cpc"] - _CPC_BEST) / (_CPC_WORST - _CPC_BEST)) * 100.0
    clicks = max(row["budget"] / row["cpc"], 1.0) if row["cpc"] > 0 else 1.0
    conv_score = min(100.0, (row["conversions"] / clicks / _CONV_RATE_BENCHMARK) * 100.0)
    eng_total = row[["likes", "comments", "shares"]].sum()
    eng_score = min(100.0, (eng_total / clicks / 0.6) * 100.0)
    return float(0.35 * ctr_score + 0.25 * cpc_score + 0.2 * eng_score + 0.2 * conv_score)


def campaign_health(df: pd.DataFrame) -> dict:
    """Compute per-campaign health scores and an aggregate distribution.

    Returns a dict with ``mean_health``, the count in each rating band, and the
    scored DataFrame (as records) for drill-down tables.
    """
    if df.empty:
        return {"mean_health": 0.0, "distribution": {}, "records": []}

    scored = df.copy()
    scored["health_score"] = scored.apply(_row_health, axis=1).round(1)

    def _band(s: float) -> str:
        if s >= 80:
            return "Excellent"
        if s >= 60:
            return "Good"
        if s >= 40:
            return "Average"
        return "Weak"

    scored["health_rating"] = scored["health_score"].apply(_band)
    distribution = scored["health_rating"].value_counts().to_dict()
    keep = ["name", "platform", "objective", "location", "health_score", "health_rating"]
    keep = [c for c in keep if c in scored.columns]
    return {
        "mean_health": round(float(scored["health_score"].mean()), 1),
        "distribution": distribution,
        "records": scored[keep].to_dict(orient="records"),
    }
