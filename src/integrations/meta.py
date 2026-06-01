"""Meta (Facebook) Marketing API integration client.

Live mode calls the Graph API Insights endpoint. Mock mode returns synthetic
records so the ETL pipeline runs end-to-end without credentials.

Docs: https://developers.facebook.com/docs/marketing-api/insights
"""

from __future__ import annotations

import requests

from src.config import settings
from src.exceptions import DataLoadError
from src.integrations.base import BasePlatformClient, PlatformRecord
from src.logger import get_logger

logger = get_logger(__name__)

_GRAPH_BASE = "https://graph.facebook.com/v21.0"


class MetaClient(BasePlatformClient):
    """Client for the Meta Marketing API."""

    source = "meta"
    platform_label = "Facebook"

    def _fetch_live(self, limit: int) -> list[PlatformRecord]:
        token = settings.meta_access_token
        account = settings.meta_ad_account_id
        if not token or not account:
            raise DataLoadError(
                "Meta live mode requires META_ACCESS_TOKEN and META_AD_ACCOUNT_ID."
            )

        url = f"{_GRAPH_BASE}/act_{account}/insights"
        params = {
            "access_token": token,
            "level": "campaign",
            "fields": ",".join(
                ["campaign_id", "campaign_name", "spend", "impressions",
                 "clicks", "ctr", "cpc", "actions"]
            ),
            "limit": limit,
        }
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        payload = resp.json().get("data", [])
        return [self._normalise(item) for item in payload]

    def _normalise(self, item: dict) -> PlatformRecord:
        """Map a Meta insights row to the unified record.

        Platform-specific dimensions not exposed by the insights call (e.g.
        creative type, target age) are resolved via the campaign metadata in a
        full implementation; sensible defaults are used here.
        """
        clicks = float(item.get("clicks", 0) or 0)
        conversions = sum(
            int(a.get("value", 0)) for a in item.get("actions", [])
            if a.get("action_type") in {"purchase", "lead", "complete_registration"}
        )
        return PlatformRecord(
            source=self.source,
            external_id=str(item.get("campaign_id", "")),
            name=str(item.get("campaign_name", "")),
            platform=self.platform_label,
            objective="Sales",
            gender="All",
            location="US",
            ad_type="Image",
            industry="E-commerce",
            day="Monday",
            budget=float(item.get("spend", 0) or 0),
            audience_age=30,
            hour=12,
            ctr=float(item.get("ctr", 0) or 0) / 100.0,  # Meta reports CTR as %.
            cpc=float(item.get("cpc", 0) or 0),
            likes=0,
            comments=0,
            shares=0,
            conversions=conversions,
        )
