"""Site / Reservoir / Pump configuration dataclasses (SDD §5.1, SDR-005).

All numeric fields carry explicit unit suffixes so unit confusion is
impossible at the type/wire boundary.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence


@dataclass(frozen=True)
class PumpConfig:
    pump_id: str
    flow_m3_per_h: float
    power_kw: float
    startup_cost: float = 0.0
    min_up_slots: int = 1
    min_down_slots: int = 1
    max_starts_per_day: int | None = None

    def __post_init__(self) -> None:
        if self.flow_m3_per_h < 0:
            raise ValueError("flow_m3_per_h must be non-negative")
        if self.power_kw < 0:
            raise ValueError("power_kw must be non-negative")
        if self.min_up_slots < 1:
            raise ValueError("min_up_slots must be >= 1")
        if self.min_down_slots < 1:
            raise ValueError("min_down_slots must be >= 1")


@dataclass(frozen=True)
class ReservoirConfig:
    capacity_m3: float
    min_op_m3: float
    max_op_m3: float
    delta_lo_m3: float = 0.0
    delta_hi_m3: float = 0.0

    def __post_init__(self) -> None:
        if not (0 <= self.min_op_m3 < self.max_op_m3 <= self.capacity_m3):
            raise ValueError(
                "Require 0 <= min_op_m3 < max_op_m3 <= capacity_m3"
            )
        if self.delta_lo_m3 < 0 or self.delta_hi_m3 < 0:
            raise ValueError("delta_*_m3 must be non-negative")


@dataclass(frozen=True)
class SiteConfig:
    site_id: str
    reservoir: ReservoirConfig
    pumps: tuple[PumpConfig, ...]

    def __post_init__(self) -> None:
        if len(self.pumps) < 1:
            raise ValueError("SiteConfig must contain at least one Pump")
        ids = [p.pump_id for p in self.pumps]
        if len(set(ids)) != len(ids):
            raise ValueError("Pump IDs within a Site must be unique")

    @classmethod
    def build(
        cls,
        site_id: str,
        reservoir: ReservoirConfig,
        pumps: Sequence[PumpConfig],
    ) -> "SiteConfig":
        return cls(site_id=site_id, reservoir=reservoir, pumps=tuple(pumps))
