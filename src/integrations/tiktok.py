"""TikTok Marketing API integration client.

Live mode calls the TikTok Business reporting endpoint. Mock mode returns
synthetic records.

Docs: https://business-api.tiktok.com/portal/docs
"""

from __future__ import annotations

import requests

from src.config import settings
from src.exceptions import DataLoadError
from src.integrations.base import BasePlatformClient, PlatformRecord
from src.logger import get_logger

logger = get_logger(__name__)

_API_BASE = "https://business-api.tiktok.com/open_api/v1.3"


class TikTokClient(BasePlatformClient):
    """Client for the TikTok Marketing API."""

    source = "tiktok"
    platform_label = "TikTok"

    def _fetch_live(self, limit: int) -> list[PlatformRecord]:
        token = settings.tiktok_access_token
        advertiser_id = settings.tiktok_advertiser_id
        if not token or not advertiser_id:
            raise DataLoadError(
                "TikTok live mode requires TIKTOK_ACCESS_TOKEN and "
                "TIKTOK_ADVERTISER_ID."
            )

        url = f"{_API_BASE}/report/integrated/get/"
        headers = {"Access-Token": token}
        params = {
            "advertiser_id": advertiser_id,
            "report_type": "BASIC",
            "data_level": "AUCTION_CAMPAIGN",
            "dimensions": '["campaign_id"]',
            "metrics": '["spend","impressions","clicks","ctr","cpc","conversion",'
            '"likes","comments","shares"]',
            "page_size": limit,
        }
        resp = requests.get(url, headers=headers, params=params, timeout=30)
        resp.raise_for_status()
        rows = resp.json().get("data", {}).get("list", [])
        return [self._normalise(r) for r in rows]

    def _normalise(self, row: dict) -> PlatformRecord:
        dims = row.get("dimensions", {})
        metrics = row.get("metrics", {})
        return PlatformRecord(
            source=self.source,
            external_id=str(dims.get("campaign_id", "")),
            name=str(metrics.get("campaign_name", "TikTok campaign")),
            platform=self.platform_label,
            objective="App Installs",
            gender="All",
            location="US",
            ad_type="Video",
            industry="Gaming",
            day="Friday",
            budget=float(metrics.get("spend", 0) or 0),
            audience_age=22,
            hour=21,
            ctr=float(metrics.get("ctr", 0) or 0) / 100.0,
            cpc=float(metrics.get("cpc", 0) or 0),
            likes=int(float(metrics.get("likes", 0) or 0)),
            comments=int(float(metrics.get("comments", 0) or 0)),
            shares=int(float(metrics.get("shares", 0) or 0)),
            conversions=int(float(metrics.get("conversion", 0) or 0)),
        )
