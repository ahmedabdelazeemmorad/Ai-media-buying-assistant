"""Automated ETL pipeline.

Extracts campaign data from each enabled platform integration, transforms it
into the unified record shape (already produced by the clients), validates it,
and loads it into PostgreSQL/SQLite via an upsert. Optionally triggers automatic
model retraining once enough new data has accumulated.

Run as a module::

    python -m src.etl.pipeline --limit 500 --auto-train
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field

from src.config import settings
from src.data.schema import NUMERIC_BOUNDS
from src.db.base import init_db, session_scope
from src.db.repository import count_campaign_records, upsert_campaign_records
from src.exceptions import MediaBuyingError
from src.integrations import build_clients
from src.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ETLResult:
    """Summary of an ETL run."""

    extracted: int = 0
    loaded: int = 0
    per_source: dict[str, int] = field(default_factory=dict)
    errors: dict[str, str] = field(default_factory=dict)
    total_records_after: int = 0
    retrained: bool = False

    def to_dict(self) -> dict:
        return {
            "extracted": self.extracted,
            "loaded": self.loaded,
            "per_source": self.per_source,
            "errors": self.errors,
            "total_records_after": self.total_records_after,
            "retrained": self.retrained,
        }


class ETLPipeline:
    """Orchestrates extract -> transform/validate -> load for all platforms."""

    def __init__(self, sources: list[str] | None = None, mock: bool | None = None) -> None:
        self.clients = build_clients(sources, mock=mock)

    def run(self, limit: int = 500, auto_train: bool = False) -> ETLResult:
        """Execute the full ETL run.

        Args:
            limit: Max records to pull per platform.
            auto_train: Retrain models if enough new data has landed.
        """
        init_db()
        result = ETLResult()
        all_records: list[dict] = []

        # ---- Extract + transform (per platform, isolated failures) ----
        for client in self.clients:
            try:
                records = client.fetch_campaigns(limit=limit)
                valid = [r.to_dict() for r in records if self._is_valid(r.to_dict())]
                all_records.extend(valid)
                result.per_source[client.source] = len(valid)
                result.extracted += len(valid)
                logger.info("[ETL] %s -> %s valid records", client.source, len(valid))
            except Exception as exc:  # noqa: BLE001 - isolate per-platform failures
                result.errors[client.source] = str(exc)
                logger.error("[ETL] %s failed: %s", client.source, exc)

        # ---- Load ----
        with session_scope() as session:
            before = count_campaign_records(session)
            result.loaded = upsert_campaign_records(session, all_records)
        with session_scope() as session:
            result.total_records_after = count_campaign_records(session)

        new_rows = max(0, result.total_records_after - before)
        logger.info("[ETL] loaded=%s new_rows~%s total=%s",
                    result.loaded, new_rows, result.total_records_after)

        # ---- Optional auto-training ----
        if auto_train:
            result.retrained = self._maybe_retrain(result.total_records_after)

        return result

    # ------------------------------------------------------------------
    @staticmethod
    def _is_valid(record: dict) -> bool:
        """Lightweight validation against numeric bounds + required fields."""
        try:
            for col, (lo, hi) in NUMERIC_BOUNDS.items():
                val = float(record.get(col, 0))
                if not (lo <= val <= hi):
                    return False
            return bool(record.get("external_id"))
        except (TypeError, ValueError):
            return False

    def _maybe_retrain(self, total_records: int) -> bool:
        """Retrain models from DB data if the threshold is met."""
        if total_records < settings.auto_train_min_new_rows:
            logger.info(
                "[ETL] %s records < threshold %s — skipping retrain",
                total_records, settings.auto_train_min_new_rows,
            )
            return False
        try:
            from src.training.auto_train import retrain_from_db

            retrain_from_db()
            return True
        except MediaBuyingError as exc:
            logger.error("[ETL] auto-train failed: %s", exc)
            return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the multi-platform ETL pipeline")
    parser.add_argument("--limit", type=int, default=500)
    parser.add_argument("--sources", nargs="*", default=None,
                        help="Subset of: meta google instagram tiktok")
    parser.add_argument("--auto-train", action="store_true")
    args = parser.parse_args()

    result = ETLPipeline(sources=args.sources).run(limit=args.limit, auto_train=args.auto_train)
    logger.info("ETL complete: %s", result.to_dict())


if __name__ == "__main__":
    main()
