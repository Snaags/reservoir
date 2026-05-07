"""Source interface and v1 constant implementations (SDD §5.2, SDR-003).

A Source produces *realised* values consumed by the simulator. This module
ships only the constant variants needed by the tracer-bullet slice;
stochastic and replay sources land in Issue 02.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np
from numpy.typing import NDArray


class DemandSource(ABC):
    @abstractmethod
    def realise(self, n_slots: int) -> NDArray[np.float64]:
        """Return realised m³-per-slot demand of length ``n_slots``."""


class PriceSource(ABC):
    @abstractmethod
    def realise(self, n_slots: int) -> NDArray[np.float64]:
        """Return realised currency-per-kWh prices of length ``n_slots``."""


class ConstantDemandSource(DemandSource):
    def __init__(self, value_m3_per_slot: float) -> None:
        if value_m3_per_slot < 0:
            raise ValueError("Demand must be non-negative")
        self._value = float(value_m3_per_slot)

    def realise(self, n_slots: int) -> NDArray[np.float64]:
        return np.full(n_slots, self._value, dtype=np.float64)


class ConstantPriceSource(PriceSource):
    def __init__(self, value_per_kwh: float) -> None:
        self._value = float(value_per_kwh)

    def realise(self, n_slots: int) -> NDArray[np.float64]:
        return np.full(n_slots, self._value, dtype=np.float64)
