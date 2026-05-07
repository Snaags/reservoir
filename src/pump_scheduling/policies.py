"""Policy base class and BaselinePolicy (SDD §5.6, SDR-001).

A Policy maps (current_level, day-ahead prices, optional forecasts,
site_config) -> next-day Pump Schedule. The Schedule is a binary
(slots_per_day, n_pumps) array, committed once per day and not revisable
intra-day (SDR-001).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np
from numpy.typing import NDArray

from pump_scheduling.config import SiteConfig

SLOTS_PER_DAY = 48


class Policy(ABC):
    policy_id: str

    @abstractmethod
    def next_schedule(
        self,
        current_level_m3: float,
        day_ahead_prices: NDArray[np.float64],
        demand_forecast: NDArray[np.float64] | None,
        price_forecast: NDArray[np.float64] | None,
        site_config: SiteConfig,
    ) -> NDArray[np.bool_]:
        """Return next Operating Day's binary schedule of shape (48, n_pumps)."""


class BaselinePolicy(Policy):
    """Deterministic comparator: every day, every pump is on for a fixed
    contiguous window starting at ``fill_start_slot`` for
    ``fill_duration_slots`` slots."""

    policy_id = "baseline"

    def __init__(
        self,
        fill_start_slot: int = 0,
        fill_duration_slots: int = 4,
    ) -> None:
        if not (0 <= fill_start_slot < SLOTS_PER_DAY):
            raise ValueError("fill_start_slot must be in [0, 48)")
        if fill_duration_slots < 0:
            raise ValueError("fill_duration_slots must be >= 0")
        if fill_start_slot + fill_duration_slots > SLOTS_PER_DAY:
            raise ValueError("fill window must fit within a 48-slot day")
        self.fill_start_slot = fill_start_slot
        self.fill_duration_slots = fill_duration_slots

    def next_schedule(
        self,
        current_level_m3: float,
        day_ahead_prices: NDArray[np.float64],
        demand_forecast: NDArray[np.float64] | None,
        price_forecast: NDArray[np.float64] | None,
        site_config: SiteConfig,
    ) -> NDArray[np.bool_]:
        n_pumps = len(site_config.pumps)
        sched = np.zeros((SLOTS_PER_DAY, n_pumps), dtype=bool)
        start = self.fill_start_slot
        end = start + self.fill_duration_slots
        sched[start:end, :] = True
        return sched
