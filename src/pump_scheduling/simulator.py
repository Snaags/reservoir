"""Pure simulator function and Trajectory dataclass (SDD §5.4, SDR-002).

The simulator is the single source of physics truth. Per-slot dynamics
implement SDD §5.4 exactly: pump inflow, capacity clipping, demand
application with lost-demand semantics (SDR-009), cost accumulation, and
signed op-band telemetry (SDR-007).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

import numpy as np
from numpy.typing import NDArray

from pump_scheduling.config import SiteConfig

SLOT_DURATION_HOURS = 0.5


@dataclass(frozen=True)
class Trajectory:
    site_config: SiteConfig
    initial_level_m3: float
    level_end_m3: NDArray[np.float64]
    pump_on: Mapping[str, NDArray[np.bool_]]
    demand_realised_m3: NDArray[np.float64]
    price_per_kwh: NDArray[np.float64]
    cost: NDArray[np.float64]
    under_supply_m3: NDArray[np.float64]
    overflow_m3: NDArray[np.float64]
    op_violation_m3: NDArray[np.float64]

    @property
    def n_slots(self) -> int:
        return int(self.level_end_m3.shape[0])

    @property
    def valid(self) -> bool:
        return bool(
            np.all(self.under_supply_m3 == 0.0)
            and np.all(self.overflow_m3 == 0.0)
            and np.all(self.op_violation_m3 == 0.0)
        )

    def total_cost(self) -> float:
        return float(self.cost.sum())


def simulate(
    schedule: NDArray[np.bool_],
    demand_trace: NDArray[np.float64],
    price_trace: NDArray[np.float64],
    initial_level_m3: float,
    site_config: SiteConfig,
) -> Trajectory:
    """Execute the per-slot pump-scheduling physics for one span.

    Parameters
    ----------
    schedule : (n_slots, n_pumps) boolean array
    demand_trace : (n_slots,) m³ realised per slot
    price_trace : (n_slots,) currency per kWh
    initial_level_m3 : starting reservoir level
    site_config : the Site whose physics applies
    """
    schedule = np.asarray(schedule, dtype=bool)
    demand_trace = np.asarray(demand_trace, dtype=np.float64)
    price_trace = np.asarray(price_trace, dtype=np.float64)

    n_pumps = len(site_config.pumps)
    if schedule.ndim != 2 or schedule.shape[1] != n_pumps:
        raise ValueError(
            f"schedule shape {schedule.shape} incompatible with "
            f"{n_pumps} pump(s)"
        )
    n_slots = schedule.shape[0]
    if demand_trace.shape != (n_slots,):
        raise ValueError("demand_trace length must match schedule")
    if price_trace.shape != (n_slots,):
        raise ValueError("price_trace length must match schedule")

    capacity = site_config.reservoir.capacity_m3
    min_op = site_config.reservoir.min_op_m3
    max_op = site_config.reservoir.max_op_m3

    if not (0.0 <= initial_level_m3 <= capacity):
        raise ValueError(
            f"initial_level_m3 {initial_level_m3} outside [0, {capacity}]"
        )

    flow_per_slot = np.array(
        [p.flow_m3_per_h * SLOT_DURATION_HOURS for p in site_config.pumps],
        dtype=np.float64,
    )
    energy_per_slot = np.array(
        [p.power_kw * SLOT_DURATION_HOURS for p in site_config.pumps],
        dtype=np.float64,
    )

    inflow = schedule.astype(np.float64) @ flow_per_slot
    energy = schedule.astype(np.float64) @ energy_per_slot
    cost = energy * price_trace

    level_end = np.empty(n_slots, dtype=np.float64)
    overflow = np.empty(n_slots, dtype=np.float64)
    under_supply = np.empty(n_slots, dtype=np.float64)

    level = float(initial_level_m3)
    for t in range(n_slots):
        pre_clip = level + inflow[t]
        if pre_clip > capacity:
            overflow[t] = pre_clip - capacity
            after_inflow = capacity
        else:
            overflow[t] = 0.0
            after_inflow = pre_clip

        d = demand_trace[t]
        if d > after_inflow:
            under_supply[t] = d - after_inflow
            level = 0.0
        else:
            under_supply[t] = 0.0
            level = after_inflow - d
        level_end[t] = level

    op_violation = np.where(
        level_end < min_op,
        level_end - min_op,
        np.where(level_end > max_op, level_end - max_op, 0.0),
    ).astype(np.float64)

    pump_on = {
        site_config.pumps[i].pump_id: schedule[:, i].copy()
        for i in range(n_pumps)
    }

    return Trajectory(
        site_config=site_config,
        initial_level_m3=float(initial_level_m3),
        level_end_m3=level_end,
        pump_on=pump_on,
        demand_realised_m3=demand_trace.copy(),
        price_per_kwh=price_trace.copy(),
        cost=cost,
        under_supply_m3=under_supply,
        overflow_m3=overflow,
        op_violation_m3=op_violation,
    )
