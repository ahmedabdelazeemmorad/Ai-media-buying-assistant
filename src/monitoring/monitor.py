"""Model monitoring: data drift (PSI) and prediction/performance tracking.

Computes the Population Stability Index (PSI) between a reference and current
distribution to detect data drift, tracks live prediction statistics, and
persists snapshots to the database for trend dashboards.

PSI interpretation (industry convention):
    < 0.10  -> stable        (status "ok")
    0.10–0.25 -> moderate    (status "warn")
    > 0.25  -> significant   (status "alert")
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from src.data.schema import NUMERIC_FEATURES
from src.logger import get_logger

logger = get_logger(__name__)

PSI_WARN = 0.10
PSI_ALERT = 0.25


def population_stability_index(
    reference: np.ndarray, current: np.ndarray, bins: int = 10
) -> float:
    """Compute PSI between a reference and current numeric distribution."""
    reference = np.asarray(reference, dtype=float)
    current = np.asarray(current, dtype=float)
    if reference.size == 0 or current.size == 0:
        return 0.0

    # Quantile-based bin edges from the reference distribution.
    quantiles = np.linspace(0, 1, bins + 1)
    edges = np.unique(np.quantile(reference, quantiles))
    if edges.size < 2:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf

    ref_pct = np.histogram(reference, bins=edges)[0] / len(reference)
    cur_pct = np.histogram(current, bins=edges)[0] / len(current)

    # Avoid division/log of zero.
    eps = 1e-6
    ref_pct = np.clip(ref_pct, eps, None)
    cur_pct = np.clip(cur_pct, eps, None)
    return float(np.sum((cur_pct - ref_pct) * np.log(cur_pct / ref_pct)))


def psi_status(psi: float) -> str:
    """Map a PSI value to an ok/warn/alert status."""
    if psi >= PSI_ALERT:
        return "alert"
    if psi >= PSI_WARN:
        return "warn"
    return "ok"


@dataclass
class DriftReport:
    """Per-feature drift report."""

    feature_psi: dict[str, float] = field(default_factory=dict)
    overall_status: str = "ok"

    def to_dict(self) -> dict:
        return {
            "feature_psi": self.feature_psi,
            "feature_status": {f: psi_status(v) for f, v in self.feature_psi.items()},
            "overall_status": self.overall_status,
        }


class ModelMonitor:
    """Detect drift and track model health, persisting snapshots to the DB."""

    def __init__(self, persist: bool = True) -> None:
        self.persist = persist

    def compute_drift(
        self, reference: pd.DataFrame, current: pd.DataFrame,
        features: list[str] | None = None,
    ) -> DriftReport:
        """Compute PSI for each numeric feature between two datasets."""
        features = features or NUMERIC_FEATURES
        report = DriftReport()
        worst = "ok"
        rank = {"ok": 0, "warn": 1, "alert": 2}
        for feat in features:
            if feat not in reference.columns or feat not in current.columns:
                continue
            psi = round(
                population_stability_index(reference[feat].values, current[feat].values), 4
            )
            report.feature_psi[feat] = psi
            status = psi_status(psi)
            if rank[status] > rank[worst]:
                worst = status
        report.overall_status = worst
        logger.info("Drift report: overall=%s details=%s", worst, report.feature_psi)

        if self.persist:
            self._persist_drift(report)
        return report

    def record_performance(self, model_name: str, metrics: dict[str, float]) -> None:
        """Persist model performance metrics (e.g. R², MAE) as snapshots."""
        if not self.persist:
            return
        try:
            from src.db.base import session_scope
            from src.db.repository import save_monitoring_record

            with session_scope() as session:
                for name, value in metrics.items():
                    save_monitoring_record(
                        session, model_name=model_name, metric_name=name,
                        metric_value=float(value), status="ok",
                    )
        except Exception as exc:  # noqa: BLE001 - monitoring must never break callers
            logger.warning("Failed to persist performance metrics: %s", exc)

    def _persist_drift(self, report: DriftReport) -> None:
        try:
            from src.db.base import session_scope
            from src.db.repository import save_monitoring_record

            with session_scope() as session:
                for feat, psi in report.feature_psi.items():
                    save_monitoring_record(
                        session, model_name="data_drift",
                        metric_name=f"psi_{feat}", metric_value=psi,
                        status=psi_status(psi),
                    )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to persist drift report: %s", exc)
