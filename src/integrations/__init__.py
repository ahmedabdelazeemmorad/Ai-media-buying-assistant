"""Ad-platform integrations (Meta, Google Ads, Instagram, TikTok)."""

from src.integrations.base import BasePlatformClient, PlatformRecord
from src.integrations.registry import build_clients, get_client

__all__ = ["BasePlatformClient", "PlatformRecord", "build_clients", "get_client"]
