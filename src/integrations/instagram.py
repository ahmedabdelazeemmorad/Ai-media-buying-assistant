"""Instagram Graph API integration client.

Pulls media-level insights for a connected Instagram Business account. Mock mode
returns synthetic records.

Docs: https://developers.facebook.com/docs/instagram-api/guides/insights
"""

from __future__ import annotations

import requests

from src.config import settings
from src.exceptions import DataLoadError
from src.integrations.base import BasePlatformClient, PlatformRecord
from src.logger import get_logger

logger = get_logger(__name__)

_GRAPH_BASE = "https://graph.facebook.com/v21.0"


class InstagramClient(BasePlatformClient):
    """Client for the Instagram Graph API."""

    source = "instagram"
    platform_label = "Instagram"

    def _fetch_live(self, limit: int) -> list[PlatformRecord]:
        token = settings.instagram_access_token
        ig_account = settings.instagram_business_account_id
        if not token or not ig_account:
            raise DataLoadError(
                "Instagram live mode requires INSTAGRAM_ACCESS_TOKEN and "
                "INSTAGRAM_BUSINESS_ACCOUNT_ID."
            )

        url = f"{_GRAPH_BASE}/{ig_account}/media"
        params = {
            "access_token": token,
            "fields": "id,caption,like_count,comments_count,"
            "insights.metric(impressions,reach,shares,saved)",
            "limit": limit,
        }
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        return [self._normalise(item) for item in resp.json().get("data", [])]

    def _normalise(self, item: dict) -> PlatformRecord:
        insights = {
            m["name"]: m["values"][0]["value"]
            for m in item.get("insights", {}).get("data", [])
            if m.get("values")
        }
        impressions = float(insights.get("impressions", 0) or 0)
        likes = int(item.get("like_count", 0) or 0)
        comments = int(item.get("comments_count", 0) or 0)
        shares = int(insights.get("shares", 0) or 0)
        return PlatformRecord(
            source=self.source,
            external_id=str(item.get("id", "")),
            name=(item.get("caption", "") or "")[:80],
            platform=self.platform_label,
            objective="Engagement",
            gender="All",
            location="US",
            ad_type="Story",
            industry="E-commerce",
            day="Saturday",
            budget=0.0,
            audience_age=26,
            hour=20,
            ctr=0.0,
            cpc=0.0,
            likes=likes,
            comments=comments,
            shares=shares,
            conversions=0,
        )
