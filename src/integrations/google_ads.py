"""Google Ads API integration client.

Live mode issues a GAQL query via the Google Ads REST ``searchStream`` endpoint.
Mock mode returns synthetic records.

Docs: https://developers.google.com/google-ads/api/docs/reporting/overview
"""

from __future__ import annotations

import requests

from src.config import settings
from src.exceptions import DataLoadError
from src.integrations.base import BasePlatformClient, PlatformRecord
from src.logger import get_logger

logger = get_logger(__name__)

_API_BASE = "https://googleads.googleapis.com/v17"

_GAQL = """
SELECT campaign.id, campaign.name, metrics.clicks, metrics.impressions,
       metrics.ctr, metrics.average_cpc, metrics.conversions, metrics.cost_micros
FROM campaign
WHERE segments.date DURING LAST_30_DAYS
LIMIT {limit}
"""


class GoogleAdsClient(BasePlatformClient):
    """Client for the Google Ads API."""

    source = "google"
    platform_label = "Google"

    def _fetch_live(self, limit: int) -> list[PlatformRecord]:
        dev_token = settings.google_ads_developer_token
        customer_id = settings.google_ads_customer_id
        refresh_token = settings.google_ads_refresh_token
        if not all([dev_token, customer_id, refresh_token]):
            raise DataLoadError(
                "Google Ads live mode requires GOOGLE_ADS_DEVELOPER_TOKEN, "
                "GOOGLE_ADS_CUSTOMER_ID and GOOGLE_ADS_REFRESH_TOKEN."
            )

        # A production client exchanges the refresh token for an access token
        # via OAuth2; omitted here for brevity. The request shape is shown.
        access_token = self._access_token(refresh_token)
        url = f"{_API_BASE}/customers/{customer_id}/googleAds:searchStream"
        headers = {
            "Authorization": f"Bearer {access_token}",
            "developer-token": dev_token,
        }
        resp = requests.post(
            url, headers=headers, json={"query": _GAQL.format(limit=limit)}, timeout=30
        )
        resp.raise_for_status()
        rows = [r for batch in resp.json() for r in batch.get("results", [])]
        return [self._normalise(r) for r in rows]

    @staticmethod
    def _access_token(refresh_token: str) -> str:  # pragma: no cover - network
        raise NotImplementedError(
            "Implement OAuth2 refresh-token exchange for live Google Ads access."
        )

    def _normalise(self, row: dict) -> PlatformRecord:
        campaign = row.get("campaign", {})
        metrics = row.get("metrics", {})
        return PlatformRecord(
            source=self.source,
            external_id=str(campaign.get("id", "")),
            name=str(campaign.get("name", "")),
            platform=self.platform_label,
            objective="Traffic",
            gender="All",
            location="US",
            ad_type="Text",
            industry="SaaS",
            day="Monday",
            budget=float(metrics.get("costMicros", 0)) / 1e6,
            audience_age=35,
            hour=12,
            ctr=float(metrics.get("ctr", 0) or 0),
            cpc=float(metrics.get("averageCpc", 0) or 0) / 1e6,
            likes=0,
            comments=0,
            shares=0,
            conversions=int(float(metrics.get("conversions", 0) or 0)),
        )
