"""Behavioural tests for ``simulate(...)`` (PRD §Testing Decisions).

Tests assert on observable outputs only; they do not inspect internal
data layout or call counts.
"""

from __future__ import annotations

import numpy as np
import pytest

from pump_scheduling.config import PumpConfig, ReservoirConfig, SiteConfig
from pump_scheduling.simulator import SLOT_DURATION_HOURS, simulate

N_SLOTS = 48


def _make_site(
    *,
    capacity_m3: float = 1000.0,
    min_op_m3: float = 200.0,
    max_op_m3: float = 800.0,
    flow_m3_per_h: float = 120.0,
    power_kw: float = 50.0,
) -> SiteConfig:
    return SiteConfig(
        site_id="S1",
        reservoir=ReservoirConfig(
            capacity_m3=capacity_m3,
            min_op_m3=min_op_m3,
            max_op_m3=max_op_m3,
        ),
        pumps=(
            PumpConfig(
                pump_id="P1",
                flow_m3_per_h=flow_m3_per_h,
                power_kw=power_kw,
            ),
        ),
    )


def test_empty_schedule_zero_demand_flat_level():
    site = _make_site()
    schedule = np.zeros((N_SLOTS, 1), dtype=bool)
    demand = np.zeros(N_SLOTS)
    price = np.full(N_SLOTS, 0.10)

    initial = (site.reservoir.min_op_m3 + site.reservoir.max_op_m3) / 2.0
    traj = simulate(schedule, demand, price, initial, site)

    assert np.allclose(traj.level_end_m3, initial)
    assert np.all(traj.under_supply_m3 == 0.0)
    assert np.all(traj.overflow_m3 == 0.0)
    assert np.all(traj.op_violation_m3 == 0.0)
    assert np.all(traj.cost == 0.0)
    assert traj.valid is True


def test_all_on_overflow_magnitude():
    site = _make_site(capacity_m3=600.0, max_op_m3=500.0, min_op_m3=100.0)
    flow_per_slot = 120.0 * SLOT_DURATION_HOURS
    schedule = np.ones((N_SLOTS, 1), dtype=bool)
    demand = np.zeros(N_SLOTS)
    price = np.zeros(N_SLOTS)

    initial = 590.0
    traj = simulate(schedule, demand, price, initial, site)

    assert np.all(traj.level_end_m3 <= site.reservoir.capacity_m3 + 1e-9)
    expected_overflow_first = (initial + flow_per_slot) - site.reservoir.capacity_m3
    assert traj.overflow_m3[0] == pytest.approx(expected_overflow_first)
    expected_total_overflow = N_SLOTS * flow_per_slot - (
        site.reservoir.capacity_m3 - initial
    )
    assert traj.overflow_m3.sum() == pytest.approx(expected_total_overflow)


def test_all_off_under_supply_magnitude():
    site = _make_site()
    schedule = np.zeros((N_SLOTS, 1), dtype=bool)
    demand_per_slot = 30.0
    demand = np.full(N_SLOTS, demand_per_slot)
    price = np.zeros(N_SLOTS)

    initial = 100.0
    traj = simulate(schedule, demand, price, initial, site)

    expected_total_demand = demand_per_slot * N_SLOTS
    expected_under = expected_total_demand - initial
    assert traj.under_supply_m3.sum() == pytest.approx(expected_under)
    assert traj.level_end_m3[-1] == pytest.approx(0.0)
    nonzero_idx = np.flatnonzero(traj.under_supply_m3)
    assert nonzero_idx.size > 0
    assert nonzero_idx[0] == 3
    assert traj.under_supply_m3[3] == pytest.approx(20.0)
    assert traj.under_supply_m3[4] == pytest.approx(30.0)


def test_op_violation_signs():
    site = _make_site(min_op_m3=300.0, max_op_m3=700.0)
    schedule = np.zeros((N_SLOTS, 1), dtype=bool)
    demand = np.zeros(N_SLOTS)
    price = np.zeros(N_SLOTS)

    traj_below = simulate(schedule, demand, price, 250.0, site)
    assert np.all(traj_below.op_violation_m3 == pytest.approx(-50.0))

    traj_above = simulate(schedule, demand, price, 750.0, site)
    assert np.all(traj_above.op_violation_m3 == pytest.approx(50.0))

    traj_inside = simulate(schedule, demand, price, 500.0, site)
    assert np.all(traj_inside.op_violation_m3 == 0.0)


def test_cost_matches_power_times_price():
    site = _make_site(power_kw=80.0)
    schedule = np.zeros((N_SLOTS, 1), dtype=bool)
    schedule[0:3, 0] = True
    schedule[10:14, 0] = True
    demand = np.zeros(N_SLOTS)
    price = np.linspace(0.05, 0.30, N_SLOTS)

    initial = 500.0
    traj = simulate(schedule, demand, price, initial, site)

    expected = 0.0
    for t in range(N_SLOTS):
        if schedule[t, 0]:
            expected += 80.0 * SLOT_DURATION_HOURS * price[t]
    assert traj.cost.sum() == pytest.approx(expected)


def test_determinism_bit_identical():
    site = _make_site()
    rng = np.random.default_rng(0)
    schedule = rng.integers(0, 2, size=(N_SLOTS, 1)).astype(bool)
    demand = rng.uniform(0, 20, size=N_SLOTS)
    price = rng.uniform(0.05, 0.30, size=N_SLOTS)

    a = simulate(schedule, demand, price, 500.0, site)
    b = simulate(schedule, demand, price, 500.0, site)

    assert np.array_equal(a.level_end_m3, b.level_end_m3)
    assert np.array_equal(a.cost, b.cost)
    assert np.array_equal(a.under_supply_m3, b.under_supply_m3)
    assert np.array_equal(a.overflow_m3, b.overflow_m3)
    assert np.array_equal(a.op_violation_m3, b.op_violation_m3)
    assert np.array_equal(a.pump_on["P1"], b.pump_on["P1"])


def test_shape_validation_rejects_mismatched_inputs():
    site = _make_site()
    schedule = np.zeros((N_SLOTS, 1), dtype=bool)
    with pytest.raises(ValueError):
        simulate(
            schedule,
            np.zeros(N_SLOTS - 1),
            np.zeros(N_SLOTS),
            500.0,
            site,
        )
    with pytest.raises(ValueError):
        simulate(np.zeros((N_SLOTS, 2), dtype=bool), np.zeros(N_SLOTS), np.zeros(N_SLOTS), 500.0, site)
    with pytest.raises(ValueError):
        simulate(schedule, np.zeros(N_SLOTS), np.zeros(N_SLOTS), -1.0, site)
