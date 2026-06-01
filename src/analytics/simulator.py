"""What-if campaign simulator.

Sweeps one or more campaign features across candidate values, re-runs the
prediction + scoring pipeline for each combination, and returns the results so
buyers can see how changes (budget, ad type, posting time, ...) move predicted
performance and the campaign score.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product

from src.logger import get_logger
from src.service import MediaBuyingService

logger = get_logger(__name__)


@dataclass
class SimulationPoint:
    """A single what-if scenario result."""

    overrides: dict
    campaign: dict
    ctr: float
    cpc: float
    conversions: int
    engagement_total: int
    score: float
    rating: str

    def to_dict(self) -> dict:
        return self.__dict__


class WhatIfSimulator:
    """Run grid simulations over a base campaign."""

    def __init__(self, service: MediaBuyingService) -> None:
        if not service.is_ready:
            raise ValueError("Service must be loaded before simulating.")
        self.service = service

    def simulate(self, base_campaign: dict, grid: dict[str, list]) -> list[SimulationPoint]:
        """Run all combinations of ``grid`` overrides on ``base_campaign``.

        Args:
            base_campaign: The reference campaign brief.
            grid: Mapping of feature -> list of candidate values to sweep.

        Returns:
            One :class:`SimulationPoint` per combination (capped at 200).
        """
        if not grid:
            return [self._evaluate(base_campaign, {})]

        keys = list(grid.keys())
        combos = list(product(*(grid[k] for k in keys)))
        if len(combos) > 200:
            logger.warning("Simulation grid has %s combos; capping at 200.", len(combos))
            combos = combos[:200]

        results = []
        for combo in combos:
            overrides = dict(zip(keys, combo))
            results.append(self._evaluate(base_campaign, overrides))
        logger.info("Simulated %s scenarios", len(results))
        return results

    def _evaluate(self, base: dict, overrides: dict) -> SimulationPoint:
        campaign = {**base, **overrides}
        analysis = self.service.analyze(campaign)
        pred = analysis.prediction
        return SimulationPoint(
            overrides=overrides,
            campaign=campaign,
            ctr=pred.ctr,
            cpc=pred.cpc,
            conversions=pred.conversions,
            engagement_total=pred.engagement.total,
            score=analysis.score.score,
            rating=analysis.score.rating.value,
        )
