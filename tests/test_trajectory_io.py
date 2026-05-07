"""Behavioural tests for ``TrajectoryIO`` (PRD §Testing Decisions).

Round-trip and SDR-004 schema-conformance checks.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from pump_scheduling.config import PumpConfig, ReservoirConfig, SiteConfig
from pump_scheduling.simulator import simulate
from pump_scheduling.trajectory_io import (
    SCHEMA_VERSION,
    SLOT_DURATION_MIN,
    TrajectoryIO,
)

N_SLOTS = 48


def _site() -> SiteConfig:
    return SiteConfig(
        site_id="S1",
        reservoir=ReservoirConfig(
            capacity_m3=1000.0, min_op_m3=200.0, max_op_m3=800.0
        ),
        pumps=(
            PumpConfig(pump_id="P1", flow_m3_per_h=120.0, power_kw=50.0),
        ),
    )


def _run_trajectory():
    site = _site()
    schedule = np.zeros((N_SLOTS, 1), dtype=bool)
    schedule[0:4, 0] = True
    demand = np.full(N_SLOTS, 5.0)
    price = np.linspace(0.05, 0.20, N_SLOTS)
    return simulate(schedule, demand, price, 500.0, site)


def test_write_then_read_roundtrip(tmp_path: Path):
    traj = _run_trajectory()
    entry = TrajectoryIO.build_site_entry(traj, policy_id="baseline")
    out = tmp_path / "rollout.json"
    TrajectoryIO.write(
        out,
        experiment_id="exp-test",
        rollout_id="r-1",
        start_iso="2026-01-01T00:00:00+00:00",
        sites=(entry,),
    )

    loaded = TrajectoryIO.read(out)
    assert loaded.schema_version == SCHEMA_VERSION
    assert loaded.experiment_id == "exp-test"
    assert loaded.rollout_id == "r-1"
    assert loaded.start_iso == "2026-01-01T00:00:00+00:00"
    assert loaded.slot_duration_min == SLOT_DURATION_MIN
    assert loaded.n_slots == N_SLOTS
    assert len(loaded.sites) == 1

    site_loaded = loaded.sites[0]
    assert site_loaded.site_id == "S1"
    assert site_loaded.policy_id == "baseline"
    assert site_loaded.config == _site()
    assert site_loaded.valid == entry.valid
    assert site_loaded.summary == entry.summary

    a = site_loaded.trajectory
    b = traj
    assert a.initial_level_m3 == b.initial_level_m3
    assert np.array_equal(a.level_end_m3, b.level_end_m3)
    assert np.array_equal(a.demand_realised_m3, b.demand_realised_m3)
    assert np.array_equal(a.price_per_kwh, b.price_per_kwh)
    assert np.array_equal(a.cost, b.cost)
    assert np.array_equal(a.under_supply_m3, b.under_supply_m3)
    assert np.array_equal(a.overflow_m3, b.overflow_m3)
    assert np.array_equal(a.op_violation_m3, b.op_violation_m3)
    assert np.array_equal(a.pump_on["P1"], b.pump_on["P1"])


def test_output_matches_sdr_004_schema(tmp_path: Path):
    traj = _run_trajectory()
    entry = TrajectoryIO.build_site_entry(traj, policy_id="baseline")
    out = tmp_path / "rollout.json"
    TrajectoryIO.write(
        out,
        experiment_id="exp-1",
        rollout_id="r-1",
        start_iso="2026-01-01T00:00:00+00:00",
        sites=(entry,),
    )

    raw = json.loads(out.read_text())
    for key in (
        "schema_version",
        "experiment_id",
        "rollout_id",
        "start_iso",
        "slot_duration_min",
        "n_slots",
        "sites",
    ):
        assert key in raw, f"missing top-level key {key}"

    assert raw["slot_duration_min"] == 30
    assert raw["n_slots"] == N_SLOTS
    assert isinstance(raw["sites"], list) and len(raw["sites"]) == 1

    site = raw["sites"][0]
    for key in ("site_id", "policy_id", "config", "valid", "summary", "columns"):
        assert key in site, f"missing site key {key}"

    cols = site["columns"]
    expected_cols = {
        "level_end_m3",
        "demand_realised_m3",
        "price_per_kwh",
        "cost",
        "under_supply_m3",
        "overflow_m3",
        "op_violation_m3",
        "pump_P1_on",
    }
    assert expected_cols.issubset(cols.keys())
    for name, arr in cols.items():
        assert len(arr) == N_SLOTS, f"column {name} has wrong length"

    for unit_field in ("level_end_m3", "demand_realised_m3", "under_supply_m3"):
        assert unit_field.endswith("_m3")
    assert "price_per_kwh" in cols

    assert site["valid"] == site["summary"]["valid"]


def test_reader_rejects_unknown_schema_version(tmp_path: Path):
    traj = _run_trajectory()
    entry = TrajectoryIO.build_site_entry(traj, policy_id="baseline")
    out = tmp_path / "rollout.json"
    TrajectoryIO.write(
        out,
        experiment_id="x",
        rollout_id="r",
        start_iso="2026-01-01T00:00:00+00:00",
        sites=(entry,),
    )

    raw = json.loads(out.read_text())
    raw["schema_version"] = "9.9.9"
    out.write_text(json.dumps(raw))

    with pytest.raises(ValueError):
        TrajectoryIO.read(out)


def test_summary_consistent_with_columns(tmp_path: Path):
    site = _site()
    schedule = np.zeros((N_SLOTS, 1), dtype=bool)
    schedule[0:2, 0] = True
    schedule[5:7, 0] = True
    demand = np.zeros(N_SLOTS)
    price = np.full(N_SLOTS, 0.10)
    traj = simulate(schedule, demand, price, 500.0, site)

    entry = TrajectoryIO.build_site_entry(traj, policy_id="baseline")
    assert entry.summary["pump_starts"] == 2
    assert entry.summary["valid"] is True
    assert entry.summary["total_cost"] == pytest.approx(traj.total_cost())
