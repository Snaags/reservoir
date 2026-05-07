"""Reservoir pump scheduling simulation and benchmarking platform.

Canonical domain terminology lives in CONTEXT.md; this package implements
the v1 tracer-bullet end-to-end Baseline rollout per docs/issues/01.
"""

from pump_scheduling.config import (
    PumpConfig,
    ReservoirConfig,
    SiteConfig,
)
from pump_scheduling.simulator import Trajectory, simulate

__all__ = [
    "PumpConfig",
    "ReservoirConfig",
    "SiteConfig",
    "Trajectory",
    "simulate",
]

SCHEMA_VERSION = "1.0.0"
SLOTS_PER_DAY = 48
SLOT_DURATION_MIN = 30
SLOT_DURATION_HOURS = 0.5
