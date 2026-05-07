"""CLI entry point for the tracer-bullet Baseline rollout (Issue 01).

Runs an EpisodeRunner against a hard-coded SiteConfig with constant
DemandSource and PriceSource, and writes the resulting Trajectory to a
JSON file at the path given on the command line.
"""

from __future__ import annotations

import argparse
import sys
import uuid
from pathlib import Path

from pump_scheduling.config import PumpConfig, ReservoirConfig, SiteConfig
from pump_scheduling.policies import BaselinePolicy
from pump_scheduling.runner import EpisodeRunner
from pump_scheduling.sources import ConstantDemandSource, ConstantPriceSource
from pump_scheduling.trajectory_io import TrajectoryIO


def _default_site_config() -> SiteConfig:
    reservoir = ReservoirConfig(
        capacity_m3=1000.0,
        min_op_m3=200.0,
        max_op_m3=800.0,
    )
    pump = PumpConfig(
        pump_id="P1",
        flow_m3_per_h=120.0,
        power_kw=50.0,
    )
    return SiteConfig(site_id="S1", reservoir=reservoir, pumps=(pump,))


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pump-scheduling",
        description=(
            "Run a one-day Baseline rollout and write a Trajectory file."
        ),
    )
    parser.add_argument(
        "--out",
        type=Path,
        required=True,
        help="Path to write the SDR-004 Trajectory JSON file.",
    )
    parser.add_argument(
        "--experiment-id",
        default="exp-tracer-bullet",
    )
    parser.add_argument(
        "--rollout-id",
        default=None,
        help="Defaults to a freshly generated UUID4.",
    )
    parser.add_argument("--start-iso", default="2026-01-01T00:00:00+00:00")
    parser.add_argument("--initial-level-m3", type=float, default=500.0)
    parser.add_argument("--demand-m3-per-slot", type=float, default=10.0)
    parser.add_argument("--price-per-kwh", type=float, default=0.15)
    parser.add_argument("--fill-start-slot", type=int, default=0)
    parser.add_argument("--fill-duration-slots", type=int, default=4)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    site_config = _default_site_config()
    policy = BaselinePolicy(
        fill_start_slot=args.fill_start_slot,
        fill_duration_slots=args.fill_duration_slots,
    )
    runner = EpisodeRunner(
        site_config=site_config,
        policy=policy,
        demand_source=ConstantDemandSource(args.demand_m3_per_slot),
        price_source=ConstantPriceSource(args.price_per_kwh),
        initial_level_m3=args.initial_level_m3,
    )

    trajectory = runner.run_one_day()
    site_entry = TrajectoryIO.build_site_entry(trajectory, policy_id=policy.policy_id)
    TrajectoryIO.write(
        args.out,
        experiment_id=args.experiment_id,
        rollout_id=args.rollout_id or f"rollout-{uuid.uuid4()}",
        start_iso=args.start_iso,
        sites=(site_entry,),
    )

    print(f"Wrote Trajectory to {args.out}")
    print(f"  valid={site_entry.valid} total_cost={site_entry.summary['total_cost']:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
