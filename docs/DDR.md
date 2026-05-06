# Design Decision Register — Reservoir Pump Scheduling

| Field | Value |
| --- | --- |
| Status | Live |
| Last updated | 2026-05-04 |
| Related artefacts | [`SDD.md`](./SDD.md), [`../CONTEXT.md`](../CONTEXT.md), [`adr/`](./adr/) |

## Status legend

| Status     | Meaning                                                                                   |
| ---------- | ----------------------------------------------------------------------------------------- |
| Open       | Identified, not yet discussed.                                                            |
| Proposed   | A recommendation exists, awaiting decision.                                               |
| Agreed     | Decision made and accepted; binding for v1.                                               |
| Deferred   | Acknowledged, deliberately postponed beyond v1.                                           |
| Rejected   | Considered and not chosen; recorded so it is not silently re-litigated.                   |
| Superseded | Replaced by a later SDR (record both directions).                                         |

## Index

| ID        | Title                                                  | Status   | ADR / Source                                                          |
| --------- | ------------------------------------------------------ | -------- | --------------------------------------------------------------------- |
| SDR-001   | Open-loop day-ahead intra-day commitment               | Agreed   | [ADR-0001](./adr/0001-open-loop-day-ahead-commitment.md)              |
| SDR-002   | Pure simulator function with thin gym wrapper          | Agreed   | [ADR-0002](./adr/0002-pure-simulator-function-with-gym-wrapper.md)    |
| SDR-003   | Source / Forecaster separation                         | Agreed   | [ADR-0003](./adr/0003-source-forecaster-separation.md)                |
| SDR-004   | Columnar JSON Trajectory schema, one file per Rollout  | Agreed   | [ADR-0004](./adr/0004-columnar-rollout-replay-schema.md)              |
| SDR-005   | Canonical domain terminology (Site / Reservoir / Pump) | Agreed   | `CONTEXT.md`                                                          |
| SDR-006   | Decision variable: binary on/off per Time Slot         | Agreed   | `CONTEXT.md`                                                          |
| SDR-007   | Three-band bound model (Physical / Operational / Planning) | Agreed | `CONTEXT.md`                                                       |
| SDR-008   | Validity gate; multi-metric eval; per-policy training scalar | Agreed | `CONTEXT.md`                                                      |
| SDR-009   | Lost-demand semantics (Markovian)                      | Agreed   | `CONTEXT.md`                                                          |
| SDR-010   | Pump operational constraints exposed as PumpConfig fields | Agreed | `CONTEXT.md`                                                          |
| SDR-011   | Independent Sites for v1; Site = Reservoir + list[Pump] | Agreed  | `CONTEXT.md`                                                          |
| SDR-012   | Daily-cadence rolling horizon across days              | Agreed   | `CONTEXT.md` + ADR-0001                                               |
| SDR-013   | Episode taxonomy: Evaluation Rollout vs Training Episode | Agreed | `CONTEXT.md`                                                          |
| SDR-014   | Initial level distribution for Episodes                | Open     | —                                                                     |
| SDR-015   | Multi-site Policy organisation (one-per-site vs shared) | Open    | —                                                                     |
| SDR-016   | Forecast horizon arithmetic (Planning Horizon vs Forecaster span) | Open | —                                                                |
| SDR-017   | Time-axis convention (DST, leap-day handling for 30-min slots) | Open | —                                                                  |
| SDR-018   | Cost components beyond electricity (wear, standing charges) | Deferred | —                                                                |
| SDR-019   | Multi-pump per Site (>1)                               | Deferred | Schema-supported in v1, not exercised                                 |
| SDR-020   | Networked / cascading Sites                            | Deferred | Will require new ADR redefining `simulate(...)`                       |
| SDR-021   | Weather as upstream Source                             | Deferred | Interface allows it; no implementation in v1                          |
| SDR-022   | Closed-loop / MPC intra-day re-planning                | Rejected | Superseded by SDR-001; revisit per ADR-0001 trigger                   |
| SDR-023   | Stochastic / robust optimisation against demand uncertainty | Rejected | Deterministic + Planning Bounds buffer chosen for v1               |
| SDR-024   | Backlogged demand semantics                            | Rejected | Lost demand chosen (SDR-009)                                          |
| SDR-025   | Continuous / multi-level discrete pump action          | Rejected | Binary on/off chosen (SDR-006)                                        |
| SDR-026   | Gym Env as the first-class API                         | Rejected | Pure simulator chosen (SDR-002)                                       |
| SDR-027   | Single combined Source/Forecast type                   | Rejected | Strict separation chosen (SDR-003)                                    |
| SDR-028   | List-of-objects per-slot Trajectory layout             | Rejected | Columnar chosen (SDR-004)                                             |

## Detailed entries

### SDR-001 — Open-loop day-ahead intra-day commitment
**Status:** Agreed · **ADR:** 0001
**Decision:** The Pump Schedule is committed once per Operating Day, before the day begins, and is not revisable intra-day. Across days, the Policy is re-invoked at day boundaries (rolling-horizon). 
**Rationale:** Mirrors the day-ahead electricity market interface; simplest comparable benchmark across MILP and RL Policies. 
**Consequences:** Schedules must be robust to demand realisation; Operational Bounds must absorb forecast error. 
**Revisit when:** We want to quantify the value of closed-loop control, or empirical demand error frequently breaches bounds.

### SDR-002 — Pure simulator function with thin gym wrapper
**Status:** Agreed · **ADR:** 0002
**Decision:** Reservoir physics live in a single pure function `simulate(schedule, demand_trace, price_trace, initial_level, site_config) -> Trajectory`. RL accesses it via a thin `gym.Env` wrapper; optimal-control code calls it directly. 
**Rationale:** One implementation of physics, used identically by every consumer. Eliminates the worst class of bug (physics drift between MILP and RL evaluators). 
**Consequences:** RL "episodes" under v1's open-loop posture are one-action-per-episode; this is acceptable. 
**Revisit when:** Vectorised batched simulation or networked Sites break the "one schedule, one trajectory" shape.

### SDR-003 — Source / Forecaster separation
**Status:** Agreed · **ADR:** 0003
**Decision:** Every exogenous signal has both a `Source` (truth, consumed by simulator) and a `Forecaster` (Forecast, consumed by Policy). They are distinct types and never share state. Canonical noun is `Source`; "Generator" is permitted in conversation but not in code. 
**Rationale:** Allows ablating policy quality and forecast quality independently; oracle/noisy/learned forecasters are drop-in. 
**Consequences:** Tests must cover the case where Source and Forecaster disagree; this is the *normal* case. 
**Revisit when:** Learned forecasters need richer context than the current `Forecaster` API exposes.

### SDR-004 — Columnar JSON Trajectory schema, one file per Rollout
**Status:** Agreed · **ADR:** 0004
**Decision:** Trajectory replay file is JSON with a columnar `columns: {field: [...]}` layout per Site, one file per Rollout, multi-site grouped, with `schema_version`, top-level `valid` flag, and pre-computed `summary`. 
**Rationale:** Manageable file count for fan-out experiments; arrays plug directly into JS charting libraries; units encoded in field names prevent unit-confusion bugs. 
**Consequences:** Field renames require a `schema_version` bump; the JS app holds a stable contract. 
**Revisit when:** Single-Rollout files exceed comfortable browser load size, or a streaming use case appears.

### SDR-005 — Canonical domain terminology
**Status:** Agreed · **Source:** `CONTEXT.md`
**Decision:** Canonical terms: **Site** (unit of optimisation), **Reservoir** (body of water), **Pump** (asset), **Demand** (exogenous draw). "Dam" demoted to informal project shorthand only. 
**Rationale:** The plan mixed "dam" and "reservoir"; without sharpening, every consumer would invent its own usage. 
**Consequences:** Code symbols, documentation, and API names must use canonical terms. 
**Revisit when:** Multi-Site networking requires a new umbrella term above `Site`.

### SDR-006 — Decision variable: binary on/off per Time Slot
**Status:** Agreed · **Source:** `CONTEXT.md`
**Decision:** Pump control is binary on/off per 30-minute Time Slot. Each Pump has fixed `flow_m3_per_h` and `power_kw` constants. 
**Rationale:** Matches typical municipal fixed-speed pumps; gives MILP a clean binary formulation and RL a discrete action space; aligns granularity with the price grid. 
**Consequences:** Variable-speed pumps cannot be modelled in v1 without rework. 
**Revisit when:** A real Site requires variable-speed (VFD) modelling; replace binary with continuous fraction in `[0,1]` and a flow–power curve.

### SDR-007 — Three-band bound model
**Status:** Agreed · **Source:** `CONTEXT.md`
**Decision:** Three nested bounds: **Physical** `[0, capacity_m3]` (simulator-enforced; clipping produces Under-supply / Overflow events), **Operational** `[min_op_m3, max_op_m3]` (telemetry-only; produces Op-Bound Violation events), **Planning** `[min_op + δ_lo, max_op − δ_hi]` (optimiser-only; invisible to simulator; `δ` defaults to 0). 
**Rationale:** Cleanly separates physics, governance, and planner concerns. Three orthogonal axes of badness make policy weaknesses diagnosable. 
**Consequences:** Simulator never crashes on bound breach; all judgement happens at the evaluation layer. 
**Revisit when:** A regulator imposes hard real-time constraints that must abort an Episode rather than record.

### SDR-008 — Validity gate; multi-metric eval; per-policy training scalar
**Status:** Agreed · **Source:** `CONTEXT.md`
**Decision:** A Rollout with any Op-Bound Violation, Under-supply, or Overflow event is **invalid** and disqualified from cost-based ranking. Valid Rollouts are ranked by Total Cost. RL Policies use a continuous level-based shaped training scalar internally; MILP Policies use Total Cost with hard constraints. 
**Rationale:** Validity is a categorical real-world property (regulatory compliance, customer service); collapsing it into a weighted sum with cost would mis-state trade-offs. RL needs gradient information *before* the wall, hence shaping. 
**Consequences:** Invalid rollouts are reported in dashboards but excluded from headline cost comparisons. λ shaping coefficients are RL hyperparameters, not domain truths. 
**Revisit when:** Real customers need a probabilistic SLA (e.g., "violations on at most 1% of slots is acceptable").

### SDR-009 — Lost-demand semantics (Markovian)
**Status:** Agreed · **Source:** `CONTEXT.md`
**Decision:** Unmet demand at slot `t` is recorded as an Under-supply event of the unmet m³ and discarded. Slot `t+1` demand is independent. 
**Rationale:** Preserves the Markov property; matches standard pump-scheduling literature; under SDR-008 the difference between lost and backlogged only matters for already-invalid policies. 
**Consequences:** State = level only. 
**Revisit when:** Empirical evidence shows real consumer behaviour produces measurable backlog effects on downstream demand.

### SDR-010 — Pump operational constraints exposed as PumpConfig fields
**Status:** Agreed · **Source:** `CONTEXT.md`
**Decision:** PumpConfig exposes `startup_cost`, `min_up_slots`, `min_down_slots`, `max_starts_per_day` as configurable fields, all defaulted to "no effect" in v1. 
**Rationale:** Covers the standard chatter-mitigation patterns without forcing one; lets us study each independently. 
**Consequences:** MILP must support all four constraint forms; RL must observe enough state to obey min-up/down constraints. 
**Revisit when:** A "realistic" preset is calibrated against real-world pump specs.

### SDR-011 — Independent Sites for v1
**Status:** Agreed · **Source:** `CONTEXT.md`
**Decision:** Sites are independent in v1. The schema accepts `pumps: list[PumpConfig]` so multi-pump is a config change. Networked or cascading Sites are explicit future work. 
**Rationale:** Enables "many sites" via parallel runs without prematurely solving the network case. 
**Consequences:** No flow / pump / demand sharing between Sites in v1. 
**Revisit when:** SDR-020 is unblocked (networked Sites).

### SDR-012 — Daily-cadence rolling horizon across days
**Status:** Agreed · **Source:** `CONTEXT.md` + ADR-0001
**Decision:** Policies are re-invoked at each day boundary with the realised level and updated forecasts. Within a day, the Pump Schedule is fixed (SDR-001). Planning Horizon `H` is a Policy-side parameter; v1 default `H = 1`. 
**Rationale:** Gives Policies access to feedback at the same cadence the world delivers new information (daily price reveal). 
**Consequences:** Policy interface must accept Forecasts for days `2..H` when `H > 1`. 
**Revisit when:** Real-world cadence diverges (e.g., intraday markets).

### SDR-013 — Episode taxonomy: Evaluation Rollout vs Training Episode
**Status:** Agreed · **Source:** `CONTEXT.md`
**Decision:** Two named `EpisodeConfig` species on the same gym wrapper: **Evaluation Rollout** (6–12 months, no resets, the canonical benchmark) and **Training Episode** (RL-only, configurable shorter, sampled initial levels, free to reset). 
**Rationale:** Decouples sample efficiency from realism; each species has different demands. 
**Consequences:** Comparisons between Policies must always run on Evaluation Rollouts; Training Episodes are private to each RL Policy. 
**Revisit when:** Offline RL or model-based RL changes the training data unit.

### SDR-014 — Initial level distribution for Episodes
**Status:** Open
**Question:** What distribution does the initial reservoir level draw from at the start of each Episode? Constant `(min_op + max_op)/2`? Uniform across `[min_op, max_op]`? Empirical from prior runs? 
**Default proposal (pending):** Uniform on `[min_op + δ_lo, max_op − δ_hi]` for Training Episodes; constant midpoint for Evaluation Rollouts (so seeds vary the *path*, not the start).

### SDR-015 — Multi-site Policy organisation
**Status:** Open
**Question:** When running multiple independent Sites, is each Site served by its own Policy instance, or by a single Policy that broadcasts a per-Site schedule? 
**Default proposal (pending):** One Policy instance per Site (matches Site independence in SDR-011).

### SDR-016 — Forecast horizon arithmetic
**Status:** Open
**Question:** Exact relationship between Planning Horizon `H` (days) and the span over which the Forecaster must produce values. Affects the Forecaster API.

### SDR-017 — Time-axis convention
**Status:** Open
**Question:** How to handle DST transitions (47- and 49-slot days), leap days, and time-zone behaviour for the `start_iso + index * slot_duration_min` reconstruction in the JS app. 
**Default proposal (pending):** All internal time is UTC; DST is a presentation-layer concern; the simulator does not see calendar effects beyond what the Sources encode in their realised values.

### SDR-018 — Cost components beyond electricity
**Status:** Deferred
**Reason:** Out of scope for v1; not present in the original plan. Pump wear, standing charges, contracted-minimum penalties, capacity charges, and reactive-power costs are all candidates. Will be revisited with a real billing model.

### SDR-019 — Multi-pump per Site (>1)
**Status:** Deferred
**Reason:** Schema permits it (SDR-011) but no MILP / RL formulation has been exercised against `len(pumps) > 1`. Will be exercised in a future iteration once a real Site demands it.

### SDR-020 — Networked / cascading Sites
**Status:** Deferred
**Reason:** Requires redefining `simulate(...)` over a flow network. Will warrant a new ADR. v1 explicitly assumes Site independence.

### SDR-021 — Weather as upstream Source
**Status:** Deferred
**Reason:** Interface accommodates it (Demand and Price Sources can take optional context) but no `WeatherSource` is built in v1. Will be built when correlated demand/price modelling becomes necessary.

### SDR-022 — Closed-loop / MPC intra-day re-planning
**Status:** Rejected · **Superseded by:** SDR-001 (intra-day open-loop)
**Reason:** Trades realism for simplicity in v1. Will be revisited per the ADR-0001 trigger to quantify the value of closed-loop control.

### SDR-023 — Stochastic / robust optimisation against demand uncertainty
**Status:** Rejected
**Considered:** Robust optimisation over an uncertainty set; stochastic programming with scenario sampling and chance constraint; soft penalty in objective. 
**Reason for rejection:** Deterministic-against-forecast optimisation with Planning Bounds as a tunable safety inset is leaner for v1 and makes robustness an experimentally measurable property (violation rate over many seeds). Stochastic / robust formulations remain candidates for future comparators.

### SDR-024 — Backlogged demand semantics
**Status:** Rejected · **Superseded by:** SDR-009
**Reason:** Lost demand preserves the Markov property and matches the literature; under the validity gate the difference is only material for already-invalid policies.

### SDR-025 — Continuous / multi-level discrete pump action
**Status:** Rejected · **Superseded by:** SDR-006
**Reason:** Binary on/off matches typical fixed-speed pumps and aligns the action grid with the price grid. Continuous is a natural future extension behind the same Pump abstraction.

### SDR-026 — Gym Env as the first-class API
**Status:** Rejected · **Superseded by:** SDR-002
**Reason:** Coupling MILP code to a stateful step/reset interface it does not need would force two physics implementations to coexist. Pure simulator + thin wrapper is strictly leaner.

### SDR-027 — Single combined Source/Forecast type
**Status:** Rejected · **Superseded by:** SDR-003
**Reason:** Conflates two concerns (truth generation, policy input) and prevents independent ablation. Forecast-as-`Source.realised + noise` is also rejected on the same grounds (cannot host learned forecasters).

### SDR-028 — List-of-objects per-slot Trajectory layout
**Status:** Rejected · **Superseded by:** SDR-004
**Reason:** Per-slot key repetition produces files ~3× larger than columnar without a corresponding readability benefit at scale. NDJSON streaming and Parquet were also considered and rejected for v1 (parser complexity in JS, premature for current data volumes).

## Change log

| Date       | Change                                                            |
| ---------- | ----------------------------------------------------------------- |
| 2026-05-04 | Initial register populated from grilling session and ADRs 1–4.    |
