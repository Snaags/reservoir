# MILPPolicy with HiGHS backend, Planning Horizon H=1, Planning Bounds

**Type:** HITL — design review of the MILP formulation required before merging
**Labels:** `needs-triage`
**Implements:** SDD §5.6 (Policies); SDR-006, SDR-007 (Planning Bounds), SDR-008 (Total Cost objective); [PRD](../prd-v1-pump-scheduling-platform.md) user stories 21, 23, 25

## What to build

A concrete `MILPPolicy` subclass of the `Policy` base class. Builds a binary mixed-integer linear program over the next 48 Time Slots from a `SiteConfig` and solves it with a pluggable solver backend (HiGHS for v1).

Scope of the MILP in this slice:

- Objective: minimise total electricity cost over the horizon, computed from the binary on/off decisions and known day-1 prices.
- Hard constraints: water-balance dynamics (level evolves with pump inflow minus forecasted demand), **Planning Bounds** `[min_op + δ_lo, max_op − δ_hi]` (with `δ` defaulting to 0 and configurable per `ReservoirConfig`).
- Integer variables: one binary per `(slot, pump)` pair, length-48 single-pump in v1.
- Solver backend abstracted behind a thin driver interface; HiGHS is the v1 implementation. Hooks for CBC and Gurobi are noted but not implemented.

**Out of scope for this slice:**

- Pump operational constraints (`startup_cost`, `min_up_slots`, `min_down_slots`, `max_starts_per_day`) — Issue 07.
- Multi-day Planning Horizon (`H > 1`) — Issue 08.
- Stochastic / robust formulations — explicitly rejected for v1 (SDR-023).

## HITL — design review

Before merge, schedule a 30-minute review of the MILP formulation covering:

- Big-M vs indicator constraint encoding for the water-balance + Planning Bounds.
- Numerical tolerance and infeasibility handling (what happens when forecasts make the problem infeasible).
- LP-relaxation behaviour and branch-and-bound parameters.
- Solver warm-start strategy across day boundaries (or explicit decision not to warm-start in v1).

## Acceptance criteria

- [ ] `MILPPolicy` is a subclass of `Policy` with `next_schedule(...)` returning a 48-element binary schedule per Pump.
- [ ] Solver backend is pluggable; HiGHS implementation included and exercised end-to-end.
- [ ] On a hand-constructed price profile with a clearly cheap window and a clearly expensive window (same demand each slot), the MILP fills only in the cheap window when feasible.
- [ ] For the same `Source` seed and `SiteConfig`, an MILP rollout has `total_cost ≤` Baseline rollout `total_cost` whenever both are Valid Rollouts.
- [ ] Setting `δ_lo > 0` or `δ_hi > 0` in `ReservoirConfig` produces a schedule that keeps the Trajectory's level within the tighter Planning Bounds (verified post-hoc on the Trajectory).
- [ ] Solver infeasibility produces a clear, recorded failure mode (no silent garbage schedule).
- [ ] Per the PRD, no unit tests in this slice — covered by CLI smoke runs.

## Blocked by

- [Issue 01](./01-tracer-bullet-baseline-rollout.md) — Tracer bullet (provides the Policy base class, simulator, runner).
- [Issue 04](./04-forecaster-interface.md) — Forecaster interface (MILP consumes demand forecasts).
- [Issue 05](./05-rollout-evaluator.md) — RolloutEvaluator (so MILP rollouts are evaluated by the same gate as Baseline).

## Notes

- Per SDR-007, the MILP enforces **Planning Bounds**, not Operational Bounds. Op Bound Violations remain a telemetry artefact only.
- Per SDR-008, the MILP's training scalar is `total_cost` with hard constraints. It does *not* consume the multi-metric summary; that is reserved for evaluation.
- The MILP construction logic should be testable in isolation (build the model from a config, inspect coefficients) so Issue 07 and Issue 08 can extend it without rebuilding the harness. The PRD does not require unit tests in v1, but structuring the code for them costs nothing now.
