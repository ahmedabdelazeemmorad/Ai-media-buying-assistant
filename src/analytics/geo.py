"""Geographic performance aggregation for choropleth heatmaps."""

from __future__ import annotations

import pandas as pd

from src.logger import get_logger

logger = get_logger(__name__)

# Map the dataset's location vocabulary to ISO-3166 alpha-3 codes for Plotly
# choropleths.
LOCATION_ISO3: dict[str, str] = {
    "US": "USA",
    "UK": "GBR",
    "Germany": "DEU",
    "France": "FRA",
    "Egypt": "EGY",
    "UAE": "ARE",
    "India": "IND",
    "Brazil": "BRA",
}


def geo_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate campaign metrics by location for a heatmap.

    Returns a DataFrame with columns: ``location``, ``iso3``, ``campaigns``,
    ``spend``, ``conversions``, ``avg_ctr``, ``avg_cpc``, ``total_engagement``.
    """
    if df.empty:
        return pd.DataFrame(
            columns=["location", "iso3", "campaigns", "spend", "conversions",
                     "avg_ctr", "avg_cpc", "total_engagement"]
        )

    work = df.copy()
    work["total_engagement"] = work[["likes", "comments", "shares"]].sum(axis=1)
    agg = (
        work.groupby("location")
        .agg(
            campaigns=("location", "size"),
            spend=("budget", "sum"),
            conversions=("conversions", "sum"),
            avg_ctr=("ctr", "mean"),
            avg_cpc=("cpc", "mean"),
            total_engagement=("total_engagement", "sum"),
        )
        .reset_index()
    )
    agg["iso3"] = agg["location"].map(LOCATION_ISO3).fillna(agg["location"])
    return agg.round(4)
