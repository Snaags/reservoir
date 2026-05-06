# RolloutEvaluator applies validity gate and computes multi-metric summary

**Type:** AFK
**Labels:** `needs-triage`
**Implements:** SDD §8; SDR-008; [PRD](../prd-v1-pump-scheduling-platform.md) user stories 35, 36, 37, 39, 42

## What to build

Introduce a `RolloutEvaluator` that takes a Trajectory and computes the fixed multi-metric summary specified in SDR-008, including the validity gate. Wire its output into `TrajectoryIO` so that every written Trajectory file carries the canonical summary and per-Site `valid` flag.

The summary fields are:

- `total_cost` (currency)
- `valid` (bool — true iff zero of every event type)
- `under_supply` — count and total m³
- `overflow` — count and total m³
- `op_violations` — count and total signed m³
- `pump_starts` — count of off→on transitions across all pumps in the Site

`RolloutEvaluator.summarise(trajectory)` is a pure function over a Trajectory; it has no side effects and does not touch the simulator or any Source/Forecaster.

The CLI prints the summary after the rollout and writes it into the Trajectory file.

## Acceptance criteria

- [ ] `RolloutEvaluator.summarise(trajectory)` returns the fixed summary structure above.
- [ ] Trajectory written by `TrajectoryIO` contains the summary in `sites[i].summary` for every Site.
- [ ] Top-level `valid` flag and per-site `valid` flag both reflect the gate (true iff zero events of any kind).
- [ ] A constructed invalid Trajectory (e.g., a Baseline rollout against demand it cannot meet) is correctly flagged invalid in both the file and the CLI summary line.
- [ ] A constructed Valid Trajectory has `total_cost` equal to the sum of the per-slot `cost` column to floating-point tolerance.
- [ ] CLI prints a one-line summary after the rollout: total_cost, valid, and counts of each event type.

## Blocked by

[Issue 01](./01-tracer-bullet-baseline-rollout.md) — Tracer bullet.

## Notes

- This is where SDR-008's validity gate is canonically applied. Every downstream consumer (Issue 11 JS app, future ranking tools) reads from the summary; the gate must not be re-implemented elsewhere.
- The Training Scalar consumed by RL is **not** a function of this evaluator — that is a private RL concern (SDR-008). RolloutEvaluator only produces the evaluation report.
- Per the PRD, no unit tests for RolloutEvaluator in v1 — covered by CLI smoke runs.
