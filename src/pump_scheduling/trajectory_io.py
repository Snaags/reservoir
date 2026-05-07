"""Trajectory serialisation in the SDR-004 columnar JSON layout.

One file per Rollout. Multi-site grouping is permitted by the schema and
exercised in Issue 09; v1 tracer-bullet writes a single Site entry.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from pump_scheduling.config import PumpConfig, ReservoirConfig, SiteConfig
from pump_scheduling.simulator import Trajectory

SCHEMA_VERSION = "1.0.0"
SUPPORTED_SCHEMA_VERSIONS = frozenset({SCHEMA_VERSION})
SLOT_DURATION_MIN = 30


@dataclass(frozen=True)
class RolloutFile:
    schema_version: str
    experiment_id: str
    rollout_id: str
    start_iso: str
    slot_duration_min: int
    n_slots: int
    sites: tuple["SiteEntry", ...]


@dataclass(frozen=True)
class SiteEntry:
    site_id: str
    policy_id: str
    config: SiteConfig
    valid: bool
    summary: dict[str, Any]
    trajectory: Trajectory


def _site_config_to_dict(cfg: SiteConfig) -> dict[str, Any]:
    return {
        "site_id": cfg.site_id,
        "reservoir": {
            "capacity_m3": cfg.reservoir.capacity_m3,
            "min_op_m3": cfg.reservoir.min_op_m3,
            "max_op_m3": cfg.reservoir.max_op_m3,
            "delta_lo_m3": cfg.reservoir.delta_lo_m3,
            "delta_hi_m3": cfg.reservoir.delta_hi_m3,
        },
        "pumps": [
            {
                "pump_id": p.pump_id,
                "flow_m3_per_h": p.flow_m3_per_h,
                "power_kw": p.power_kw,
                "startup_cost": p.startup_cost,
                "min_up_slots": p.min_up_slots,
                "min_down_slots": p.min_down_slots,
                "max_starts_per_day": p.max_starts_per_day,
            }
            for p in cfg.pumps
        ],
    }


def _site_config_from_dict(d: dict[str, Any]) -> SiteConfig:
    r = d["reservoir"]
    reservoir = ReservoirConfig(
        capacity_m3=float(r["capacity_m3"]),
        min_op_m3=float(r["min_op_m3"]),
        max_op_m3=float(r["max_op_m3"]),
        delta_lo_m3=float(r.get("delta_lo_m3", 0.0)),
        delta_hi_m3=float(r.get("delta_hi_m3", 0.0)),
    )
    pumps = tuple(
        PumpConfig(
            pump_id=str(p["pump_id"]),
            flow_m3_per_h=float(p["flow_m3_per_h"]),
            power_kw=float(p["power_kw"]),
            startup_cost=float(p.get("startup_cost", 0.0)),
            min_up_slots=int(p.get("min_up_slots", 1)),
            min_down_slots=int(p.get("min_down_slots", 1)),
            max_starts_per_day=p.get("max_starts_per_day"),
        )
        for p in d["pumps"]
    )
    return SiteConfig(site_id=str(d["site_id"]), reservoir=reservoir, pumps=pumps)


def _summarise(trajectory: Trajectory) -> dict[str, Any]:
    pump_starts = 0
    for col in trajectory.pump_on.values():
        arr = col.astype(np.int8)
        diffs = np.diff(np.concatenate(([0], arr)))
        pump_starts += int((diffs == 1).sum())

    under = trajectory.under_supply_m3
    over = trajectory.overflow_m3
    op = trajectory.op_violation_m3
    return {
        "total_cost": float(trajectory.cost.sum()),
        "valid": trajectory.valid,
        "under_supply": {
            "count": int((under > 0).sum()),
            "total_m3": float(under.sum()),
        },
        "overflow": {
            "count": int((over > 0).sum()),
            "total_m3": float(over.sum()),
        },
        "op_violations": {
            "count": int((op != 0).sum()),
            "total_signed_m3": float(op.sum()),
        },
        "pump_starts": pump_starts,
    }


def _site_entry_to_dict(entry: SiteEntry) -> dict[str, Any]:
    cfg = entry.config
    traj = entry.trajectory
    columns: dict[str, list[float] | list[bool]] = {
        "level_end_m3": traj.level_end_m3.tolist(),
        "demand_realised_m3": traj.demand_realised_m3.tolist(),
        "price_per_kwh": traj.price_per_kwh.tolist(),
        "cost": traj.cost.tolist(),
        "under_supply_m3": traj.under_supply_m3.tolist(),
        "overflow_m3": traj.overflow_m3.tolist(),
        "op_violation_m3": traj.op_violation_m3.tolist(),
    }
    for p in cfg.pumps:
        columns[f"pump_{p.pump_id}_on"] = [
            bool(x) for x in traj.pump_on[p.pump_id].tolist()
        ]
    return {
        "site_id": entry.site_id,
        "policy_id": entry.policy_id,
        "config": _site_config_to_dict(cfg),
        "valid": entry.valid,
        "summary": entry.summary,
        "initial_level_m3": traj.initial_level_m3,
        "columns": columns,
    }


def _site_entry_from_dict(d: dict[str, Any]) -> SiteEntry:
    cfg = _site_config_from_dict(d["config"])
    cols = d["columns"]
    pump_on = {
        p.pump_id: np.asarray(cols[f"pump_{p.pump_id}_on"], dtype=bool)
        for p in cfg.pumps
    }
    trajectory = Trajectory(
        site_config=cfg,
        initial_level_m3=float(d["initial_level_m3"]),
        level_end_m3=np.asarray(cols["level_end_m3"], dtype=np.float64),
        pump_on=pump_on,
        demand_realised_m3=np.asarray(cols["demand_realised_m3"], dtype=np.float64),
        price_per_kwh=np.asarray(cols["price_per_kwh"], dtype=np.float64),
        cost=np.asarray(cols["cost"], dtype=np.float64),
        under_supply_m3=np.asarray(cols["under_supply_m3"], dtype=np.float64),
        overflow_m3=np.asarray(cols["overflow_m3"], dtype=np.float64),
        op_violation_m3=np.asarray(cols["op_violation_m3"], dtype=np.float64),
    )
    return SiteEntry(
        site_id=str(d["site_id"]),
        policy_id=str(d["policy_id"]),
        config=cfg,
        valid=bool(d["valid"]),
        summary=dict(d["summary"]),
        trajectory=trajectory,
    )


class TrajectoryIO:
    """Read / write Rollout files in the SDR-004 columnar JSON layout."""

    @staticmethod
    def build_site_entry(
        trajectory: Trajectory,
        policy_id: str,
    ) -> SiteEntry:
        summary = _summarise(trajectory)
        return SiteEntry(
            site_id=trajectory.site_config.site_id,
            policy_id=policy_id,
            config=trajectory.site_config,
            valid=trajectory.valid,
            summary=summary,
            trajectory=trajectory,
        )

    @staticmethod
    def write(
        path: str | Path,
        *,
        experiment_id: str,
        rollout_id: str,
        start_iso: str,
        sites: Sequence[SiteEntry],
    ) -> None:
        if not sites:
            raise ValueError("Rollout must contain at least one Site entry")
        n_slots_set = {s.trajectory.n_slots for s in sites}
        if len(n_slots_set) != 1:
            raise ValueError("All sites in a Rollout must share n_slots")
        (n_slots,) = n_slots_set
        payload = {
            "schema_version": SCHEMA_VERSION,
            "experiment_id": experiment_id,
            "rollout_id": rollout_id,
            "start_iso": start_iso,
            "slot_duration_min": SLOT_DURATION_MIN,
            "n_slots": n_slots,
            "sites": [_site_entry_to_dict(s) for s in sites],
        }
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, sort_keys=False)

    @staticmethod
    def read(path: str | Path) -> RolloutFile:
        path = Path(path)
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        version = data.get("schema_version")
        if version not in SUPPORTED_SCHEMA_VERSIONS:
            raise ValueError(
                f"Unsupported schema_version {version!r}; "
                f"supported: {sorted(SUPPORTED_SCHEMA_VERSIONS)}"
            )
        sites = tuple(_site_entry_from_dict(s) for s in data["sites"])
        return RolloutFile(
            schema_version=str(version),
            experiment_id=str(data["experiment_id"]),
            rollout_id=str(data["rollout_id"]),
            start_iso=str(data["start_iso"]),
            slot_duration_min=int(data["slot_duration_min"]),
            n_slots=int(data["n_slots"]),
            sites=sites,
        )
