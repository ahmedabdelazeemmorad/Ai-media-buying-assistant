"""Audience segmentation via K-Means clustering.

Clusters campaign records into audience/performance segments and profiles each
cluster (dominant platform/objective, average performance) for the segmentation
dashboard.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from src.logger import get_logger

logger = get_logger(__name__)

_NUMERIC = ["budget", "audience_age", "hour", "ctr", "cpc", "conversions"]


@dataclass
class SegmentationResult:
    """Result of an audience segmentation run."""

    n_segments: int
    labels: list[int] = field(default_factory=list)
    profiles: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"n_segments": self.n_segments, "profiles": self.profiles}


def segment_audiences(df: pd.DataFrame, n_segments: int = 4, seed: int = 42) -> SegmentationResult:
    """Cluster campaigns into ``n_segments`` audience/performance groups."""
    if df.empty or len(df) < n_segments:
        return SegmentationResult(n_segments=0)

    numeric_cols = [c for c in _NUMERIC if c in df.columns]
    X = StandardScaler().fit_transform(df[numeric_cols].fillna(0.0))
    km = KMeans(n_clusters=n_segments, random_state=seed, n_init=10)
    labels = km.fit_predict(X)

    work = df.copy()
    work["segment"] = labels

    profiles: list[dict] = []
    for seg in range(n_segments):
        sub = work[work["segment"] == seg]
        if sub.empty:
            continue
        profile = {
            "segment": int(seg),
            "size": int(len(sub)),
            "avg_age": round(float(sub["audience_age"].mean()), 1),
            "avg_budget": round(float(sub["budget"].mean()), 2),
            "avg_ctr": round(float(sub["ctr"].mean()), 4),
            "avg_cpc": round(float(sub["cpc"].mean()), 3),
            "avg_conversions": round(float(sub["conversions"].mean()), 1),
            "top_platform": _mode(sub, "platform"),
            "top_objective": _mode(sub, "objective"),
            "top_location": _mode(sub, "location"),
        }
        profiles.append(profile)

    logger.info("Segmented %s campaigns into %s clusters", len(df), n_segments)
    return SegmentationResult(
        n_segments=n_segments, labels=labels.tolist(), profiles=profiles
    )


def _mode(df: pd.DataFrame, col: str) -> str:
    if col not in df.columns or df[col].empty:
        return "-"
    modes = df[col].mode()
    return str(modes.iloc[0]) if not modes.empty else "-"
