"""Forecaster interface and PerfectForecaster (SDD §5.3, SDR-003).

A Forecaster is strictly distinct from a Source: it produces what the
Policy sees, never the truth by accident. The full taxonomy
(Noisy / Climatological / learned) arrives in Issue 04.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np
from numpy.typing import NDArray

from pump_scheduling.sources import DemandSource, PriceSource


class DemandForecaster(ABC):
    @abstractmethod
    def forecast(self, n_slots: int) -> NDArray[np.float64]: ...


class PriceForecaster(ABC):
    @abstractmethod
    def forecast(self, n_slots: int) -> NDArray[np.float64]: ...


class PerfectDemandForecaster(DemandForecaster):
    """Oracle forecaster that returns Source truth verbatim."""

    def __init__(self, source: DemandSource) -> None:
        self._source = source

    def forecast(self, n_slots: int) -> NDArray[np.float64]:
        return self._source.realise(n_slots).copy()


class PerfectPriceForecaster(PriceForecaster):
    def __init__(self, source: PriceSource) -> None:
        self._source = source

    def forecast(self, n_slots: int) -> NDArray[np.float64]:
        return self._source.realise(n_slots).copy()
