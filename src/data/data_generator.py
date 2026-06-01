"""Synthetic campaign dataset generator.

Produces a realistic-looking advertising dataset with *learnable signal*: the
target metrics (CTR, CPC, engagement, conversions) are deterministic functions
of the input features plus controlled noise. This lets the training pipeline
fit genuinely predictive models without requiring proprietary ad-platform data.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.data.schema import (
    AD_TYPES,
    DAYS,
    GENDERS,
    INDUSTRIES,
    LOCATIONS,
    OBJECTIVES,
    PLATFORMS,
)
from src.logger import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Effect tables — multiplicative modifiers applied to the base CTR/CPC.
# Values are illustrative but internally consistent (video > image, etc.).
# ---------------------------------------------------------------------------
_PLATFORM_CTR = {
    "Facebook": 1.00, "Instagram": 1.20, "Google": 1.45, "TikTok": 1.35,
    "LinkedIn": 0.75, "YouTube": 1.10, "Twitter": 0.85, "Snapchat": 1.05,
}
_AD_TYPE_CTR = {
    "Image": 1.00, "Video": 1.40, "Carousel": 1.20, "Story": 1.15, "Text": 0.70,
}
_OBJECTIVE_CTR = {
    "Awareness": 0.80, "Traffic": 1.20, "Engagement": 1.30,
    "Leads": 1.00, "Sales": 1.10, "App Installs": 0.95,
}
_PLATFORM_CPC = {
    "Facebook": 0.90, "Instagram": 1.00, "Google": 1.60, "TikTok": 0.80,
    "LinkedIn": 2.20, "YouTube": 1.10, "Twitter": 1.05, "Snapchat": 0.75,
}
_INDUSTRY_CPC = {
    "E-commerce": 1.00, "Finance": 1.80, "Healthcare": 1.50, "Education": 0.90,
    "Real Estate": 1.40, "Travel": 1.10, "Gaming": 0.80, "SaaS": 1.60,
}


def _peak_hour_factor(hour: np.ndarray) -> np.ndarray:
    """Engagement peaks around midday and evening (smooth bimodal curve)."""
    midday = np.exp(-((hour - 13) ** 2) / 18.0)
    evening = np.exp(-((hour - 20) ** 2) / 10.0)
    return 0.6 + 0.6 * np.maximum(midday, evening)


def _weekend_factor(day: pd.Series) -> np.ndarray:
    """Slightly higher engagement on weekends."""
    return np.where(day.isin(["Saturday", "Sunday"]), 1.15, 1.0)


def generate_campaign_data(
    n_rows: int = 20_000,
    seed: int = 42,
) -> pd.DataFrame:
    """Generate a synthetic campaign dataset with learnable target signal.

    Args:
        n_rows: Number of campaign records to generate.
        seed: Random seed for reproducibility.

    Returns:
        A :class:`pandas.DataFrame` containing all feature and target columns.
    """
    logger.info("Generating %s synthetic campaign rows (seed=%s)", n_rows, seed)
    rng = np.random.default_rng(seed)

    # ---- Features ----
    platform = rng.choice(PLATFORMS, n_rows)
    objective = rng.choice(OBJECTIVES, n_rows)
    gender = rng.choice(GENDERS, n_rows, p=[0.4, 0.4, 0.2])
    location = rng.choice(LOCATIONS, n_rows)
    ad_type = rng.choice(AD_TYPES, n_rows)
    industry = rng.choice(INDUSTRIES, n_rows)
    day = rng.choice(DAYS, n_rows)
    hour = rng.integers(0, 24, n_rows)
    audience_age = rng.integers(18, 65, n_rows)
    # Budget is log-normally distributed (most campaigns small, few large).
    budget = np.round(rng.lognormal(mean=6.0, sigma=0.8, size=n_rows), 2)
    budget = np.clip(budget, 5.0, 200_000.0)

    df = pd.DataFrame(
        {
            "platform": platform,
            "objective": objective,
            "gender": gender,
            "location": location,
            "ad_type": ad_type,
            "industry": industry,
            "day": day,
            "hour": hour,
            "audience_age": audience_age,
            "budget": budget,
        }
    )

    # ---- Derived multiplicative effects ----
    ctr_mult = (
        df["platform"].map(_PLATFORM_CTR).to_numpy()
        * df["ad_type"].map(_AD_TYPE_CTR).to_numpy()
        * df["objective"].map(_OBJECTIVE_CTR).to_numpy()
        * _peak_hour_factor(hour)
        * _weekend_factor(df["day"])
    )
    # Younger audiences click a little more; effect is mild and bounded.
    age_factor = np.clip(1.3 - (audience_age - 18) / 100.0, 0.8, 1.3)
    ctr_mult *= age_factor

    base_ctr = 0.018  # 1.8% baseline click-through-rate
    ctr_noise = rng.normal(1.0, 0.15, n_rows)
    ctr = np.clip(base_ctr * ctr_mult * ctr_noise, 0.0005, 0.30)

    cpc_mult = (
        df["platform"].map(_PLATFORM_CPC).to_numpy()
        * df["industry"].map(_INDUSTRY_CPC).to_numpy()
    )
    base_cpc = 0.45
    cpc_noise = rng.normal(1.0, 0.18, n_rows)
    # Higher CTR tends to lower effective CPC (better quality/relevance).
    cpc = np.clip(base_cpc * cpc_mult * cpc_noise / (1 + ctr * 4), 0.02, 15.0)

    # Impressions scale with budget and (inverse) CPC.
    impressions = np.clip((budget / cpc) / np.maximum(ctr, 1e-4), 100, None)
    clicks = impressions * ctr

    # ---- Engagement (depends on clicks, platform, ad type) ----
    eng_base = clicks * rng.normal(0.5, 0.08, n_rows)
    likes = np.round(np.clip(eng_base * 1.0, 0, None)).astype(int)
    comments = np.round(np.clip(eng_base * 0.12 * rng.normal(1, 0.2, n_rows), 0, None)).astype(int)
    shares = np.round(np.clip(eng_base * 0.07 * rng.normal(1, 0.2, n_rows), 0, None)).astype(int)

    # ---- Conversions (depends on clicks, objective, industry) ----
    conv_rate = np.where(
        df["objective"].isin(["Sales", "Leads", "App Installs"]).to_numpy(),
        0.05,
        0.015,
    )
    conversions = np.round(
        np.clip(clicks * conv_rate * rng.normal(1, 0.2, n_rows), 0, None)
    ).astype(int)

    df["ctr"] = np.round(ctr, 5)
    df["cpc"] = np.round(cpc, 3)
    df["likes"] = likes
    df["comments"] = comments
    df["shares"] = shares
    df["conversions"] = conversions

    logger.info("Dataset generated: shape=%s", df.shape)
    return df


def main() -> None:
    """CLI entry point: write a sample dataset to ``data/campaigns.csv``."""
    from src.config import settings

    out_path = settings.data_path / "campaigns.csv"
    df = generate_campaign_data()
    df.to_csv(out_path, index=False)
    logger.info("Wrote sample dataset to %s", out_path)


if __name__ == "__main__":
    main()
