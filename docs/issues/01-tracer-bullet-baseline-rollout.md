# Tracer bullet — minimal one-day Baseline rollout writes a Trajectory file

**Type:** AFK
**Labels:** `needs-triage`
**Implements:** SDD §3, §5; SDR-002, SDR-005, SDR-006, SDR-007 (planning bounds with δ=0), SDR-009, SDR-011 (one Site, one Pump), [PRD](../prd-v1-pump-scheduling-platform.md) user stories 1, 2, 10–13, 18–20, 26–29, 32–34, 40

## What to build

End-to-end smoke that wires every layer of the v1 platform with the simplest possible thing in each. Running a CLI command on a hard-coded `SiteConfig` produces a one-Operating-Day **Trajectory** file in the SDR-004 columnar JSON shape.

Concretely, this slice introduces in their *simplest* form:

- `SiteConfig`, `ReservoirConfig`, `PumpConfig` dataclasses with explicit unit suffixes in field names.
- A constant `DemandSource` and constant `PriceSource` (each returns a fixed per-slot array; no stochasticity yet).
- A `PerfectForecaster` for both signals (since the rest of the Forecaster stack lands in Issue 04).
- A `Policy` base class with `next_schedule(...)` and one concrete subclass: `BaselinePolicy` that fills at a fixed Time Slot each day.
- The pure simulator function `simulate(schedule, demand_trace, price_trace, initial_level, site_config) -> Trajectory`. Includes per-slot physics: pump inflow, clipping at `[0, capacity_m3]`, lost demand, and emission of `under_supply_m3`, `overflow_m3`, `op_violation_m3` events.
- An `EpisodeRunner` that owns a copy of its `Policy` and its environment, calls `Policy.next_schedule(...)` at the day boundary, executes via `simulate(...)`, and stitches the result into a Trajectory.
- `TrajectoryIO` that writes a SDR-004-conformant JSON file (write only — read may land later in this slice if cheap, otherwise Issue 04/05).
- A CLI entry point that runs the rollout end-to-end and writes the Trajectory file to a configurable path.

`simulate(...)` and `TrajectoryIO` ship with unit tests in this slice — the v1 minimum-viable test scope from the PRD.

## Acceptance criteria

- [ ] A `SiteConfig` (one Reservoir, one Pump) can be declared in code and passed to the runner.
- [ ] Constant `DemandSource` and `PriceSource` produce flat per-slot arrays of the configured size.
- [ ] `BaselinePolicy` returns a 48-element binary `Pump Schedule` per its fixed-slot fill rule.
- [ ] `simulate(...)` executes one Operating Day and returns a Trajectory with the per-slot columns specified in SDR-004 (`level_end_m3`, `pump_<id>_on`, `demand_realised_m3`, `price_per_kwh`, `cost`, `under_supply_m3`, `overflow_m3`, `op_violation_m3`).
- [ ] `TrajectoryIO.write(...)` emits a JSON file conforming to SDR-004: top-level `schema_version`, `experiment_id`, `rollout_id`, `start_iso`, `slot_duration_min`, `n_slots`, and a `sites` array with one entry containing `site_id`, `config`, `valid`, `summary`, and `columns`.
- [ ] Tests for `simulate(...)`: empty schedule + zero demand → flat level; all-on schedule → overflow events of expected magnitude; all-off schedule against demand exceeding initial level → under-supply events of expected magnitude; signed `op_violation_m3` agrees with band membership; cost matches `power_kw * 0.5 * price` summed over the schedule; identical inputs → bit-identical column arrays.
- [ ] Tests for `TrajectoryIO`: round-trip — a Trajectory written and read produces an identical Trajectory; output matches SDR-004 schema (versions, lengths, units in field names, per-pump column naming); reader rejects an unsupported `schema_version`.
- [ ] CLI command runs the rollout against the hard-coded config and writes a Trajectory file to a path passed on the command line.

## Blocked by

None — can start immediately.

## Notes

- The PRD limits v1 unit tests to `simulate(...)` and `TrajectoryIO`. Other components in this slice are integration-tested through the CLI smoke run.
- `valid` and `summary` may be partially populated in this slice (`valid` = true for any rollout with no events, `summary` may be a stub). Issue 05 (`RolloutEvaluator`) is the deep module that owns those calculations canonically; this slice only needs the JSON shape correct.
- No Forecaster taxonomy yet — `PerfectForecaster` is sufficient until Issue 04 introduces the rest.
- No multi-day yet — the EpisodeRunner runs exactly one Operating Day in this slice. Issue 03 generalises to N days.
