"""EpisodeRunner: orchestrates Policy + environment for a Rollout.

Owns its own Policy and Source/Forecaster references. Enforces the
intra-day open-loop / daily rolling-cadence contract (SDR-001, SDR-012).
This v1 slice runs exactly one Operating Day; multi-day spans land in
Issue 03.
"""

from __future__ import annotations

from dataclasses import dataclass

from pump_scheduling.config import SiteConfig
from pump_scheduling.forecasters import (
    PerfectDemandForecaster,
    PerfectPriceForecaster,
)
from pump_scheduling.policies import SLOTS_PER_DAY, Policy
from pump_scheduling.simulator import Trajectory, simulate
from pump_scheduling.sources import DemandSource, PriceSource


@dataclass
class EpisodeRunner:
    site_config: SiteConfig
    policy: Policy
    demand_source: DemandSource
    price_source: PriceSource
    initial_level_m3: float

    def run_one_day(self) -> Trajectory:
        demand_forecaster = PerfectDemandForecaster(self.demand_source)
        price_forecaster = PerfectPriceForecaster(self.price_source)

        day_ahead_prices = price_forecaster.forecast(SLOTS_PER_DAY)
        demand_forecast_day1 = demand_forecaster.forecast(SLOTS_PER_DAY)

        schedule = self.policy.next_schedule(
            current_level_m3=self.initial_level_m3,
            day_ahead_prices=day_ahead_prices,
            demand_forecast=demand_forecast_day1,
            price_forecast=None,
            site_config=self.site_config,
        )

        demand_trace = self.demand_source.realise(SLOTS_PER_DAY)
        price_trace = self.price_source.realise(SLOTS_PER_DAY)

        return simulate(
            schedule=schedule,
            demand_trace=demand_trace,
            price_trace=price_trace,
            initial_level_m3=self.initial_level_m3,
            site_config=self.site_config,
        )
