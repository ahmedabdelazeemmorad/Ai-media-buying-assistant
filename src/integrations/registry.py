"""Factory for building the set of enabled platform clients."""

from __future__ import annotations

from src.config import settings
from src.integrations.base import BasePlatformClient
from src.integrations.google_ads import GoogleAdsClient
from src.integrations.instagram import InstagramClient
from src.integrations.meta import MetaClient
from src.integrations.tiktok import TikTokClient

_CLIENTS: dict[str, type[BasePlatformClient]] = {
    "meta": MetaClient,
    "google": GoogleAdsClient,
    "instagram": InstagramClient,
    "tiktok": TikTokClient,
}


def get_client(source: str, mock: bool | None = None) -> BasePlatformClient:
    """Instantiate a single client by ``source`` name."""
    source = source.lower()
    if source not in _CLIENTS:
        raise KeyError(f"Unknown platform source '{source}'. Known: {list(_CLIENTS)}")
    use_mock = settings.integrations_mock if mock is None else mock
    return _CLIENTS[source](mock=use_mock)


def build_clients(
    sources: list[str] | None = None, mock: bool | None = None
) -> list[BasePlatformClient]:
    """Build clients for the requested sources (all platforms by default)."""
    sources = sources or list(_CLIENTS)
    return [get_client(s, mock=mock) for s in sources]
