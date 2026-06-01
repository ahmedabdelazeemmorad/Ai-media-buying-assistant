"""Pydantic request/response models for the FastAPI layer.

These mirror the internal feature schema while adding validation and OpenAPI
documentation. Keeping them separate from the core domain dataclasses lets the
API contract evolve independently of internal representations.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from src.data.schema import (
    AD_TYPES,
    DAYS,
    GENDERS,
    INDUSTRIES,
    LOCATIONS,
    OBJECTIVES,
    PLATFORMS,
)


class CampaignRequest(BaseModel):
    """Input campaign brief to be analysed."""

    platform: str = Field(..., examples=["Instagram"], description="Ad platform")
    budget: float = Field(..., gt=0, le=1_000_000, examples=[500.0])
    objective: str = Field(..., examples=["Sales"])
    audience_age: int = Field(..., ge=13, le=90, examples=[28])
    gender: str = Field(..., examples=["All"])
    location: str = Field(..., examples=["US"])
    ad_type: str = Field(..., examples=["Video"])
    industry: str = Field(..., examples=["E-commerce"])
    day: str = Field(..., examples=["Saturday"])
    hour: int = Field(..., ge=0, le=23, examples=[20])

    model_config = {
        "json_schema_extra": {
            "example": {
                "platform": "Instagram",
                "budget": 500.0,
                "objective": "Sales",
                "audience_age": 28,
                "gender": "All",
                "location": "US",
                "ad_type": "Video",
                "industry": "E-commerce",
                "day": "Saturday",
                "hour": 20,
            }
        }
    }


class EngagementResponse(BaseModel):
    likes: int
    comments: int
    shares: int
    total: int


class PredictionResponse(BaseModel):
    ctr: float
    cpc: float
    engagement: EngagementResponse
    conversions: int
    estimated_clicks: float
    estimated_impressions: float


class ScoreResponse(BaseModel):
    score: float
    rating: Literal["Excellent", "Good", "Average", "Weak"]
    components: dict[str, float]


class RecommendationResponse(BaseModel):
    title: str
    detail: str
    severity: Literal["high", "medium", "low"]
    category: str


class AnalysisResponse(BaseModel):
    """Full analysis response: prediction + score + recommendations."""

    prediction: PredictionResponse
    score: ScoreResponse
    recommendations: list[RecommendationResponse]


class HealthResponse(BaseModel):
    status: str
    models_loaded: bool


class OptionsResponse(BaseModel):
    """Allowed categorical values, useful for populating UI dropdowns."""

    platforms: list[str] = PLATFORMS
    objectives: list[str] = OBJECTIVES
    genders: list[str] = GENDERS
    locations: list[str] = LOCATIONS
    ad_types: list[str] = AD_TYPES
    industries: list[str] = INDUSTRIES
    days: list[str] = DAYS


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    permissions: list[str]


class UserCreate(BaseModel):
    email: str
    password: str = Field(..., min_length=6)
    full_name: str = ""
    role: Literal["admin", "analyst", "viewer"] = "viewer"


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool


# ---------------------------------------------------------------------------
# Integrations / ETL
# ---------------------------------------------------------------------------
class ETLRunRequest(BaseModel):
    sources: list[str] | None = Field(
        default=None, description="Subset of meta/google/instagram/tiktok"
    )
    limit: int = Field(default=500, ge=1, le=5000)
    auto_train: bool = False


class ETLRunResponse(BaseModel):
    extracted: int
    loaded: int
    per_source: dict[str, int]
    errors: dict[str, str]
    total_records_after: int
    retrained: bool


# ---------------------------------------------------------------------------
# Explainability / ranking / chat / forecasting
# ---------------------------------------------------------------------------
class ExplainResponse(BaseModel):
    method: str
    base_value: float
    contributions: dict[str, float]
    top_features: list[dict]


class RankRequest(BaseModel):
    campaigns: list[CampaignRequest]
    objective: Literal["score", "ctr", "low_cpc", "conversions", "engagement"] = "score"


class ChatRequest(BaseModel):
    question: str
    context: str = ""


class ChatResponse(BaseModel):
    answer: str
    llm_live: bool


class ForecastRequest(BaseModel):
    metric: Literal["conversions", "ctr", "cpc", "budget", "likes"] = "conversions"
    periods: int = Field(default=14, ge=1, le=90)


class InsightRequest(CampaignRequest):
    """Campaign brief for an AI insights narrative."""
