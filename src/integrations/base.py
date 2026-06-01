"""Base class and shared types for ad-platform integration clients.

Each concrete client knows how to call one platform's reporting API and map its
proprietary response into the project's unified :class:`PlatformRecord` shape.

To keep the project runnable without credentials, every client supports a
**mock mode** (``settings.integrations_mock``) that synthesises realistic
records via the existing data generator. Flip ``INTEGRATIONS_MOCK=false`` and
provide credentials to pull live data through the same interface.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass

import pandas as pd

from src.data.data_generator import generate_campaign_data
from src.data.schema import ALL_TARGET_COLUMNS, FEATURE_COLUMNS
from src.logger import get_logger

logger = get_logger(__name__)


@dataclass
class PlatformRecord:
    """A single normalised campaign record from any platform."""

    source: str
    external_id: str
    name: str
    # Features
    platform: str
    objective: str
    gender: str
    location: str
    ad_type: str
    industry: str
    day: str
    budget: float
    audience_age: int
    hour: int
    # Targets
    ctr: float
    cpc: float
    likes: int
    comments: int
    shares: int
    conversions: int

    def to_dict(self) -> dict:
        return asdict(self)


class BasePlatformClient(ABC):
    """Abstract integration client with a shared mock-data path."""

    #: Lower-case platform identifier used as the ``source`` column.
    source: str = "base"
    #: Display name used in the synthetic ``platform`` feature.
    platform_label: str = "Facebook"

    def __init__(self, mock: bool = True, seed: int = 0) -> None:
        self.mock = mock
        self.seed = seed

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def fetch_campaigns(self, limit: int = 500) -> list[PlatformRecord]:
        """Fetch and normalise recent campaigns.

        Routes to :meth:`_fetch_mock` or :meth:`_fetch_live` based on mode.
        """
        if self.mock:
            logger.info("[%s] Fetching %s mock campaigns", self.source, limit)
            return self._fetch_mock(limit)
        logger.info("[%s] Fetching live campaigns (limit=%s)", self.source, limit)
        return self._fetch_live(limit)

    # ------------------------------------------------------------------
    # Mock path (shared)
    # ------------------------------------------------------------------
    def _fetch_mock(self, limit: int) -> list[PlatformRecord]:
        """Generate realistic synthetic records pinned to this platform."""
        # Distinct seed per platform keeps external_ids stable & non-overlapping.
        df = generate_campaign_data(n_rows=limit, seed=hash(self.source) % 9973 + self.seed)
        df["platform"] = self.platform_label
        return [self._row_to_record(i, row) for i, row in df.iterrows()]

    def _row_to_record(self, idx: int, row: pd.Series) -> PlatformRecord:
        feat = {c: row[c] for c in FEATURE_COLUMNS}
        tgt = {c: row[c] for c in ALL_TARGET_COLUMNS}
        return PlatformRecord(
            source=self.source,
            external_id=f"{self.source}-{idx:06d}",
            name=f"{self.platform_label} {feat['objective']} #{idx:04d}",
            budget=float(feat["budget"]),
            audience_age=int(feat["audience_age"]),
            hour=int(feat["hour"]),
            objective=str(feat["objective"]),
            gender=str(feat["gender"]),
            location=str(feat["location"]),
            ad_type=str(feat["ad_type"]),
            industry=str(feat["industry"]),
            day=str(feat["day"]),
            platform=str(feat["platform"]),
            ctr=float(tgt["ctr"]),
            cpc=float(tgt["cpc"]),
            likes=int(tgt["likes"]),
            comments=int(tgt["comments"]),
            shares=int(tgt["shares"]),
            conversions=int(tgt["conversions"]),
        )

    # ------------------------------------------------------------------
    # Live path (per-platform)
    # ------------------------------------------------------------------
    @abstractmethod
    def _fetch_live(self, limit: int) -> list[PlatformRecord]:
        """Call the platform's live API and return normalised records.

        Implementations should raise :class:`NotImplementedError` (or a domain
        error) when required credentials are missing.
        """
