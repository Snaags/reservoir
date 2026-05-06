# PRD — v1 Reservoir Pump Scheduling Simulation and Benchmarking Platform

| Field | Value |
| --- | --- |
| Status | Draft v0.1 |
| Date | 2026-05-06 |
| Triage label | `needs-triage` |
| Companion artefacts | [`SDD.md`](./SDD.md), [`DDR.md`](./DDR.md), [`../CONTEXT.md`](../CONTEXT.md), [`adr/`](./adr/) |

## Problem Statement

A modeller has a water **Reservoir** filled by a **Pump** that consumes electricity at a half-hourly **Electricity Price**. They want to minimise the cost of pumping while keeping the level inside **Operational Bounds**, given uncertain **Demand**. They have no platform to express, run, and compare candidate **Policies** end-to-end. There is no shared simulator, no reusable evaluation harness, no canonical **Trajectory** format that downstream visualisation can rely on, and no way to benchmark an optimal-control approach against a deterministic **Baseline Policy** on the same realised data.

## Solution

Deliver a v1 platform that, given a **Site** configuration and stochastic **Sources** for **Demand** and **Electricity Price**, runs an **Evaluation Rollout** (months long, no inter-day reset) under a chosen **Policy** and emits a **Trajectory** in the columnar JSON contract from SDR-004. The platform contains a **Baseline Policy** and an **MILP Policy** for v1. The platform is structured so that an **RL Policy** can plug in later through the same `Policy` base class and the same gym wrapper, without any change to the simulator or the evaluation harness.

The architecture follows the **Source / Forecaster** separation (SDR-003), the **pure simulator + thin gym wrapper** layering (SDR-002), the **intra-day open-loop / daily rolling-cadence** control posture (SDR-001 and SDR-012), and the **three-band bound model** with the **validity gate** for evaluation (SDR-007 and SDR-008).

## User Stories

1. As a modeller, I want to declare a `SiteConfig` containing a `ReservoirConfig` and a `list[PumpConfig]`, so that I can describe the asset I am simulating in one place.
2. As a modeller, I want every value in my `SiteConfig` to carry an explicit unit suffix (`_m3`, `_kw`, `_kwh`, `_min`), so that I cannot silently confuse kW with MW or m³ with litres.
3. As a modeller, I want a `DemandSource` interface with both a stochastic implementation and a file-replay implementation, so that I can swap synthetic data for historical data without touching the simulator.
4. As a modeller, I want a `PriceSource` with the same two implementations, so that synthetic and historical pricing follow the same contract.
5. As a modeller, I want every stochastic Source to take an explicit seed, so that runs are bit-for-bit reproducible.
6. As an optimisation engineer, I want a `Forecaster` interface that is strictly distinct from `Source`, so that the **Policy** is forced to consume forecasts and never the truth by accident.
7. As an optimisation engineer, I want a `PerfectForecaster` available, so that I can measure the upper bound on policy performance.
8. As an optimisation engineer, I want a `NoisyForecaster(σ)`, so that I can sweep forecast quality as an experimental axis.
9. As a modeller, I want a `ClimatologicalForecaster` defaulted for v1 demand, so that the Policy has a realistic noise-free profile to plan against.
10. As a modeller, I want a single pure function `simulate(...)` that returns a complete `Trajectory`, so that there is exactly one implementation of physics in the system.
11. As a modeller, I want `simulate(...)` to clip level at `[0, capacity_m3]` and emit `under_supply_m3` and `overflow_m3` events, so that I never have to special-case impossible water states.
12. As a modeller, I want `simulate(...)` to emit a signed `op_violation_m3` whenever the level falls outside `[min_op_m3, max_op_m3]`, so that governance breaches are visible in telemetry without affecting physics.
13. As a modeller, I want unmet demand at slot `t` to be lost rather than backlogged into slot `t+1`, so that the system stays Markov and matches SDR-009.
14. As an RL researcher, I want a `gym.Env` wrapper around `simulate(...)` that accepts an `EpisodeConfig`, so that I can train policies with standard RL tooling.
15. As an RL researcher, I want two named `EpisodeConfig` species — `EvaluationRolloutConfig` and `TrainingEpisodeConfig` — so that training and evaluation are different *configurations* of the same environment, not different environments.
16. As an RL researcher, I want a `TrainingEpisodeConfig` to control episode length, initial-level distribution, and reset behaviour, so that I can shape sample efficiency without forking the simulator.
17. As an RL researcher, I want the gym wrapper to expose a continuous level-based shaping reward plus event penalties, so that the agent gets gradient information before hitting a wall (SDR-008).
18. As a modeller, I want a single `Policy` base class with a `next_schedule(current_level, day_ahead_prices, demand_forecast, price_forecast, site_config)` method, so that every policy speaks the same interface.
19. As a modeller, I want the `Policy` to commit a 48-binary **Pump Schedule** at each day boundary that cannot be revised intra-day, so that the system honours the open-loop ADR (SDR-001).
20. As a modeller, I want a `BaselinePolicy` that fills to `max_op_m3` at a fixed slot every day, so that I have a yardstick against which other Policies are measured.
21. As an optimisation engineer, I want an `MILPPolicy` that builds a mixed-integer linear program from `SiteConfig`, so that I can produce cost-optimal schedules under deterministic forecasts.
22. As an optimisation engineer, I want `MILPPolicy` to encode `startup_cost`, `min_up_slots`, `min_down_slots`, and `max_starts_per_day` whenever those `PumpConfig` fields are non-default, so that the produced schedule does not chatter unrealistically.
23. As an optimisation engineer, I want `MILPPolicy` to enforce **Planning Bounds** as hard constraints rather than the **Operational Bounds**, so that demand-forecast error is absorbed by the configurable inset δ rather than the solver tolerance.
24. As an optimisation engineer, I want `MILPPolicy` to accept a **Planning Horizon** `H ≥ 1` parameter, so that I can experiment with multi-day lookahead without changing any other component.
25. As an optimisation engineer, I want the MILP solver backend to be pluggable (HiGHS for v1, with hooks for CBC and Gurobi), so that we can swap solvers without rewriting the policy.
26. As a modeller, I want an `EpisodeRunner` that owns a copy of its `Policy` and its environment, so that producing a `Trajectory` is a self-contained operation with no shared mutable state with the caller.
27. As a modeller, I want the `EpisodeRunner` to alternate calls between policy and environment in a clear loop, so that the data flow at every day boundary is obvious in the code.
28. As a maintainer, I want the `EpisodeRunner`'s inputs and outputs to be fully serialisable, so that in v2 the runner can be hoisted to a separate process for parallel rollouts without redesign.
29. As a modeller, I want the `EpisodeRunner` to be the place where SDR-001 (intra-day open-loop) and SDR-012 (daily rolling cadence) are physically enforced, so that those rules are not silently re-implemented in each Policy.
30. As a modeller, I want an `EvaluationRollout` to span 6–12 months of simulated time without any inter-day reset, so that the level state propagates continuously across **Operating Days** as in reality.
31. As a modeller, I want the same `EpisodeRunner` to produce both an `EvaluationRolloutConfig` Trajectory and a `TrainingEpisodeConfig` Trajectory, so that there is no second orchestration surface to maintain.
32. As a modeller, I want a `TrajectoryIO` module that serialises a `Trajectory` to columnar JSON per SDR-004, so that the JS replay app has a stable wire contract.
33. As a modeller, I want `TrajectoryIO` to emit `schema_version`, `experiment_id`, `rollout_id`, `start_iso`, `slot_duration_min`, `n_slots`, and a top-level `valid` flag, so that the JS app can refuse unsupported versions and short-circuit on invalid rollouts.
34. As a modeller, I want `TrajectoryIO` to round-trip — read what it has written and produce an identical `Trajectory` — so that downstream tooling can rely on the format without ambiguity.
35. As an analyst, I want a `RolloutEvaluator` that applies the SDR-008 validity gate and computes the multi-metric summary (`total_cost`, `valid`, `under_supply` count and m³, `overflow` count and m³, `op_violations` count and signed m³, `pump_starts`), so that policies are compared on the same fixed structure.
36. As an analyst, I want only **Valid Rollouts** to be ranked by **Total Cost**, so that an unsafe policy cannot win a benchmark by being cheap.
37. As an analyst, I want invalid rollouts reported in dashboards with clear reasons, so that I can diagnose policy failures rather than silently filtering them out.
38. As a non-technical viewer, I want the JS replay app to render a **Site**'s level over time, the pump on/off pattern, the realised demand, and the realised price, so that I can see what the policy actually did over the rollout.
39. As a non-technical viewer, I want a clearly visible status banner showing whether the rollout was valid, so that I do not mistake a disqualified policy for a successful one.
40. As an experimenter, I want a CLI / experiment harness that takes an experiment config and produces one Trajectory file per Rollout, so that I can run policy comparisons reproducibly.
41. As an experimenter, I want all sites in a single Rollout grouped into one file (per SDR-004), so that file count stays manageable across many experiments.
42. As an experimenter, I want every Trajectory file to carry the resolved `SiteConfig` and the `policy_id` it was produced under, so that I can reconstruct any run from the file alone.
43. As a modeller, I want the same Source seeds and the same initial level used across all Policies in a comparison, so that the only varying axis is the Policy under test.
44. As a maintainer, I want the v1 schema to permit `pumps: list[PumpConfig]` with `len(pumps) > 1`, so that adding a multi-pump Site later is a config change rather than a code change.
45. As a maintainer, I want the v1 system to assume independent Sites, so that introducing networked Sites later is an explicit migration rather than a silent infection of the schema.
46. As a maintainer, I want every external interface (`Source`, `Forecaster`, `Policy`, `EpisodeRunner` IO) to use canonical domain terms from `CONTEXT.md`, so that a new contributor can navigate the code via the glossary.

## Implementation Decisions

The following are accepted from the prior grilling session and the SDD; this PRD does not re-litigate them.

- **Single source of physics truth** is a pure function `simulate(schedule, demand_trace, price_trace, initial_level, site_config) -> Trajectory`. All other components consume it. (SDR-002)
- **Source and Forecaster are distinct interfaces.** Each exogenous signal — Demand, Price (Weather later) — has a `Source` (truth) and a `Forecaster` (policy input). Forecasters never share state with their corresponding Source. (SDR-003)
- **Policy is a single base class** with a `next_schedule(...)` method. v1 ships `BaselinePolicy` and `MILPPolicy`; an `RLPolicy` is a future subclass. There is no separate top-level "policy module" per algorithm.
- **EpisodeRunner is the orchestration deep module.** It owns a copy of its `Policy` and its environment, alternates calls between them in a documented loop, and produces a `Trajectory`. It enforces intra-day open-loop commitment (SDR-001) and daily rolling cadence (SDR-012). Its inputs and outputs are serialisable so that v2 can move it to its own process.
- **Gym wrapper is thin.** It carries no physics; it adapts `simulate(...)` to the gym `Env` interface and applies RL-only reward shaping. `EvaluationRolloutConfig` and `TrainingEpisodeConfig` are different `EpisodeConfig` instances on the same wrapper. (SDR-013)
- **MILP backend is pluggable.** HiGHS is the v1 default; the policy depends on a solver-driver abstraction so CBC and Gurobi can be added without policy changes.
- **MILPPolicy enforces Planning Bounds, not Operational Bounds, as hard constraints.** Operational Bounds appear only in telemetry. (SDR-007)
- **Pump operational constraints** (`startup_cost`, `min_up_slots`, `min_down_slots`, `max_starts_per_day`) are `PumpConfig` fields with no-effect defaults. The MILP and RL wrapper both respect them when set. (SDR-010)
- **Trajectory is columnar JSON per SDR-004.** One file per Rollout, multi-site grouped, units in field names, per-pump column `pump_<id>_on`, pre-computed `summary`, `schema_version` from day one.
- **Validity gate (SDR-008) is applied by `RolloutEvaluator`.** A Rollout with any `under_supply`, `overflow`, or `op_violation` event is invalid. Only valid Rollouts are ranked by `total_cost`. The training scalar consumed by RL is *not* a function of `RolloutEvaluator` output; it is a private RL concern in the gym wrapper.
- **Demand is lost on under-supply** (Markovian). State during simulation is the level alone. (SDR-009)
- **Determinism contract.** Given identical `Source` seeds, identical `SiteConfig`, identical initial level, and identical Policy, two runs of `EpisodeRunner` produce byte-identical Trajectory files.
- **Module boundaries respect the gym-vs-MILP separation.** `simulate(...)`, `Source`, `Forecaster`, `Policy`, `EpisodeRunner`, `TrajectoryIO`, and `RolloutEvaluator` import nothing from gym. The gym wrapper imports them but never the other way around.

## Testing Decisions

- **What makes a good test.** A v1 test exercises the *external behaviour* of a deep module — its inputs and observable outputs — and asserts nothing about internal data layout, private helpers, or call counts. A test that breaks when the inside of the module is refactored without changing its contract is a bad test.
- **Modules under test in v1: `simulate(...)` and `TrajectoryIO` only.** This is a deliberate minimum-viable choice. The other deep modules either build on these (`EpisodeRunner`, `MILPPolicy`) or are simple enough that smoke runs in the CLI provide adequate coverage at this stage.
- **`simulate(...)` test surface.** Constructed scenarios with hand-checkable expected outputs:
    - Empty schedule + zero demand starting at midpoint level produces a flat level trajectory and zero events.
    - All-on schedule that would overflow produces `overflow_m3` events of the expected magnitude and a level that never exceeds `capacity_m3`.
    - All-off schedule against demand that exceeds initial level produces an `under_supply_m3` event of the expected magnitude and a final level of zero.
    - Demand below operational bound produces a signed negative `op_violation_m3`; level above operational bound produces a signed positive value; values inside the band produce zero.
    - Cost matches `power_kw * 0.5 * price` summed over the schedule, to floating-point tolerance.
    - Determinism: identical inputs produce a Trajectory with bit-identical column arrays.
- **`TrajectoryIO` test surface.** Round-trip and contract checks:
    - A Trajectory written and re-read produces an identical Trajectory (level, columns, summary, valid, all metadata).
    - Output JSON matches the SDR-004 schema: top-level `schema_version`, `n_slots` consistent with column lengths, units present in field names, `summary.valid` consistent with the column events, per-pump columns named `pump_<pump_id>_on`.
    - Reader rejects an unknown `schema_version` rather than misrendering.
    - File for a multi-site Rollout contains one entry per Site under `sites`, each with its own resolved `config` and `summary`.
- **Prior art.** None — this is a greenfield codebase.
- **Out-of-scope tests for v1.** No unit tests for `Source`, `Forecaster`, `Policy` subclasses, `EpisodeRunner`, gym wrapper, or `RolloutEvaluator` in v1. Smoke runs through the CLI (one Baseline rollout, one MILP rollout, validating the Trajectory file passes `TrajectoryIO` round-trip) serve as integration coverage.

## Out of Scope

- **Any `RLPolicy` implementation.** The interfaces accommodate one; building it is post-v1.
- **Closed-loop / MPC intra-day re-planning.** SDR-022 (rejected).
- **Stochastic / robust optimisation formulations.** SDR-023 (rejected for v1).
- **Backlogged demand.** SDR-024 (rejected).
- **Multi-pump Sites with `len(pumps) > 1` exercised end-to-end.** Schema permits, MILP supports the iteration, but no v1 example or test exercises it. SDR-019 (deferred).
- **Networked / cascading Sites.** SDR-020 (deferred). Will require its own ADR redefining the simulator over a flow network.
- **`WeatherSource`.** Interface accommodates it; not built. SDR-021 (deferred).
- **Cost components beyond electricity.** SDR-018 (deferred).
- **Variable-speed (VFD) pumps.** SDR-025 (rejected for v1).
- **Live / streaming visualisation; Parquet/Arrow Trajectory output; NDJSON streaming.** SDR-028 and SDR-004's rejected alternatives.
- **DST / leap-day handling beyond a UTC convention.** SDR-017 (open). v1 assumes UTC throughout.
- **Initial-level distribution policy for Episodes.** SDR-014 (open). v1 default proposal pending decision.
- **Multi-site Policy organisation rules.** SDR-015 (open). v1 default is one Policy instance per Site.
- **Production deployment, observability beyond Trajectory files, multi-tenancy.** Not in scope.

## Further Notes

- The PRD is intentionally narrow: deliver an end-to-end Baseline-vs-MILP comparison that produces SDR-004-conformant Trajectory files, with `simulate(...)` and `TrajectoryIO` as the only modules under unit test. Everything else is integration-tested through CLI smoke runs.
- The decision to write tests for only two modules in v1 reflects an explicit minimum-viable stance. As the platform grows toward an `RLPolicy`, expect a follow-up PRD to expand the test surface — particularly to `MILPPolicy` (where output behaviour against constructed price/demand cases is highly amenable to behavioural testing) and `EpisodeRunner` (where the day-boundary rolling-cadence contract is easy to break silently).
- The `EpisodeRunner` design — owning copies of its policy and environment, with serialisable I/O — pre-empts the v2 desire to parallelise rollouts across processes. No code change required at v2 entry to that boundary; only a process-spawning harness around the runner.
- The triage label is `needs-triage`; assign appropriate workstream / priority labels at triage. No issue tracker is currently configured for this repository, so this PRD lives in `docs/` until one is.
- This PRD is a v1 capture point. Subsequent PRDs should reference SDRs from `DDR.md` rather than restating decisions.
