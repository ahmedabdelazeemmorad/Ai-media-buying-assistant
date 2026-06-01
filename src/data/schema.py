"""Single source of truth for the campaign feature space and target columns.

Every other module (data generation, preprocessing, models, API schemas)
imports these definitions so the feature contract stays consistent end-to-end.
"""

from __future__ import annotations

from typing import Final

# ---------------------------------------------------------------------------
# Categorical feature vocabularies
# ---------------------------------------------------------------------------
PLATFORMS: Final[list[str]] = [
    "Facebook",
    "Instagram",
    "Google",
    "TikTok",
    "LinkedIn",
    "YouTube",
    "Twitter",
    "Snapchat",
]

OBJECTIVES: Final[list[str]] = [
    "Awareness",
    "Traffic",
    "Engagement",
    "Leads",
    "Sales",
    "App Installs",
]

GENDERS: Final[list[str]] = ["Male", "Female", "All"]

LOCATIONS: Final[list[str]] = [
    "US",
    "UK",
    "Germany",
    "France",
    "Egypt",
    "UAE",
    "India",
    "Brazil",
]

AD_TYPES: Final[list[str]] = ["Image", "Video", "Carousel", "Story", "Text"]

INDUSTRIES: Final[list[str]] = [
    "E-commerce",
    "Finance",
    "Healthcare",
    "Education",
    "Real Estate",
    "Travel",
    "Gaming",
    "SaaS",
]

DAYS: Final[list[str]] = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

# ---------------------------------------------------------------------------
# Column groupings used by the preprocessor / models
# ---------------------------------------------------------------------------
CATEGORICAL_FEATURES: Final[list[str]] = [
    "platform",
    "objective",
    "gender",
    "location",
    "ad_type",
    "industry",
    "day",
]

NUMERIC_FEATURES: Final[list[str]] = [
    "budget",
    "audience_age",
    "hour",
]

FEATURE_COLUMNS: Final[list[str]] = CATEGORICAL_FEATURES + NUMERIC_FEATURES

# ---------------------------------------------------------------------------
# Target columns, grouped by the model that owns them
# ---------------------------------------------------------------------------
TARGETS: Final[dict[str, list[str]]] = {
    "ctr": ["ctr"],
    "cpc": ["cpc"],
    "engagement": ["likes", "comments", "shares"],
    "conversion": ["conversions"],
}

ALL_TARGET_COLUMNS: Final[list[str]] = [
    col for cols in TARGETS.values() for col in cols
]

# Reasonable validation bounds for numeric inputs.
NUMERIC_BOUNDS: Final[dict[str, tuple[float, float]]] = {
    "budget": (1.0, 1_000_000.0),
    "audience_age": (13.0, 90.0),
    "hour": (0.0, 23.0),
}
