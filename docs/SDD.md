# Solution Design Document — Reservoir Pump Scheduling

| Field | Value |
| --- | --- |
| Status | Draft v0.1 (pre-implementation) |
| Date | 2026-05-04 |
| Scope | v1 single-site offline simulation and policy benchmarking platform |
| Companion artefacts | [`CONTEXT.md`](../CONTEXT.md), [`docs/DDR.md`](./DDR.md), [`docs/adr/`](./adr/) |

## 1. Purpose

Define a system that minimises the electricity cost of pumping water into a reservoir while keeping its level within operational and physical bounds, given uncertain demand and day-ahead electricity prices. The system is built to compare candidate **Policies** (optimal-control and reinforcement-learning) against a deterministic **Baseline Policy** over long evaluation periods, and to surface the resulting **Trajectories** to a small JS replay app for non-technical audiences.

## 2. Problem context

- The pump is the only controllable asset; its on/off state at each 30-minute **Time Slot** determines electricity drawn and water added.
- Electricity prices for the next 24 hours are known one day ahead. Prices beyond that are **Forecast**, not known.
- Water **Demand** is exogenous and uncertain. The current realisation is observed only as it happens.
- Water level must stay within governance-defined **Operational Bounds** and physical capacity bounds. Violations are recorded; under our evaluation gate they are disqualifying.
- Eventually the system must run for many reservoirs, each with its own configuration. Cascade and network coupling are explicit future work.

## 3. Solution overview

The system has five layered components, each with a single responsibility:

```
┌──────────────────────────────────────────────────────────────────┐
│  Episode runner (CLI / experiment harness)                       │
│  ─ orchestrates EvaluationRollouts and TrainingEpisodes          │
└──────────┬───────────────────────────────────┬───────────────────┘
           │                                   │
           ▼                                   ▼
┌─────────────────────┐               ┌──────────────────────────┐
│  Policy             │               │  Sources (truth)         │
│  ─ MILP             │               │  ─ DemandSource          │
│  ─ RL (via gym)     │◀──forecast────│  ─ PriceSource           │
│  ─ Baseline         │               │  ─ (future) WeatherSource│
└──────────┬──────────┘               └──────────┬───────────────┘
           │ schedule                            │ realised values
           ▼                                     ▼
┌──────────────────────────────────────────────────────────────────┐
│  Pure simulator function                                         │
│    simulate(schedule, demand_trace, price_trace,                 │
│             initial_level, site_config) -> Trajectory            │
└──────────┬───────────────────────────────────────────────────────┘
           ▼
┌──────────────────────────────────────────────────────────────────┐
│  Trajectory  →  columnar JSON file  →  JS replay app             │
└──────────────────────────────────────────────────────────────────┘
```

Single source of physics truth: the pure `simulate(...)` function. Optimal-control code calls it directly; RL code reaches it through a thin gym `Env` wrapper. (See SDR-002.)

## 4. Domain model

Canonical terms are defined in [`CONTEXT.md`](../CONTEXT.md). Headline relationships:

- A **Site** owns one **Reservoir** and `>= 1` **Pumps** (v1: exactly one).
- A **Pump Schedule** is a binary vector of length 48 per **Operating Day**, committed once before the day begins and **not revised intra-day**.
- A **Policy** is invoked at each day boundary with `(current_level, day-ahead prices, forecasts for days 2..H)` and returns the next day's **Pump Schedule**. The number of days `H` it considers is the **Planning Horizon**.
- A **Rollout** chains many Operating Days with no level reset between them.
- Three nested bound bands: **Planning Bounds** ⊆ **Operational Bounds** ⊆ **Physical Bounds**. Only Physical is enforced inside the simulator; the other two surface as telemetry.

## 5. Component specifications

### 5.1 Site / Reservoir / Pump configuration

```
SiteConfig
  site_id: str
  reservoir: ReservoirConfig
  pumps: list[PumpConfig]            # length 1 in v1, schema permits >1

ReservoirConfig
  capacity_m3: float                 # physical upper bound
  min_op_m3: float                   # operational lower bound
  max_op_m3: float                   # operational upper bound
  delta_lo_m3: float = 0.0           # planning band inset (lower)
  delta_hi_m3: float = 0.0           # planning band inset (upper)

PumpConfig
  pump_id: str
  flow_m3_per_h: float
  power_kw: float
  startup_cost: float = 0.0          # currency per off→on transition
  min_up_slots: int = 1              # 1 ⇒ no constraint
  min_down_slots: int = 1
  max_starts_per_day: int | None = None
```

Time grid: `slot_duration_min = 30`, `slots_per_day = 48`. All flows are converted to per-slot volume by `flow_m3_per_h * 0.5`. All energies are `power_kw * 0.5` kWh per slot.

### 5.2 Sources

Every exogenous signal has a `Source` interface that produces *realised* values consumed by the simulator. Two implementations per signal are required:

- **Stochastic source** — parameterised by a `*SourceConfig` and a seed; method `.realise(start, n_slots, context) -> ndarray`.
- **Replay source** — backed by a file; same interface.

In v1: `DemandSource`, `PriceSource`. `WeatherSource` is permitted by the interface but not built.

### 5.3 Forecasters

Every signal also has a `Forecaster` — a strictly distinct type from `Source` — that produces a **Forecast** for the **Policy**'s lookahead horizon. The Forecaster is what the Policy sees; it is *never* the same object as the Source. Standard implementations:

- `PerfectForecaster` — sees Source truth (oracle benchmark).
- `NoisyForecaster(σ)` — Source + i.i.d. Gaussian noise.
- `ClimatologicalForecaster` — noiseless mean profile (default v1 demand forecast).
- Hooks for arbitrary statistical / ML / DL forecasters, used principally with the optimal-control track.

(See SDR-003.)

### 5.4 Pure simulator

```
simulate(
  schedule:           ndarray[bool, (n_slots, n_pumps)],
  demand_trace:       ndarray[float, n_slots],     # realised, m³ per slot
  price_trace:        ndarray[float, n_slots],     # realised, currency per kWh
  initial_level_m3:   float,
  site_config:        SiteConfig,
) -> Trajectory
```

Per-slot dynamics:
1. Compute pump inflow `inflow_t = sum_p flow_per_slot * schedule[t, p]`.
2. Tentative level `L' = clip(level_t + inflow_t, 0, capacity)`. Record `overflow_m3 = max(0, level_t + inflow_t − capacity)`.
3. Apply demand: `available = L'`. Record `under_supply_m3 = max(0, demand_t − available)`. New level `level_{t+1} = max(0, L' − demand_t)`.
4. Compute slot cost: `energy_t = sum_p power_kw_p * 0.5 * schedule[t, p]`; `cost_t = energy_t * price_t`.
5. Record `op_violation_m3` as the signed shortfall outside `[min_op, max_op]`.

Unmet demand is **lost**, not backlogged — preserves the Markov property (see SDR-009).

### 5.5 Gym wrapper

A thin `gym.Env` adapter exposes the simulator for RL. It supports two `EpisodeConfig`s:

- **EvaluationRolloutConfig** — length 6–12 months, fixed sampled initial level, no resets, single action per `step()` (the full 48-binary day schedule, since v1 is intra-day open-loop).
- **TrainingEpisodeConfig** — RL-only; configurable shorter length, sampled initial level distribution, resets between consecutive episodes.

Both produce `Trajectory` objects. The wrapper carries no physics — it delegates to `simulate(...)`. Reward shaping for RL (continuous level-based shaping plus event penalties) is applied in the wrapper, not the simulator.

### 5.6 Policies

```
Policy.next_schedule(
  current_level_m3: float,
  day_ahead_prices: ndarray[float, 48],
  demand_forecast:  ndarray[float, 48 * (H-1)] | None,     # H > 1 only
  price_forecast:   ndarray[float, 48 * (H-1)] | None,
  site_config:      SiteConfig,
) -> ndarray[bool, (48, n_pumps)]
```

Implementations in scope for v1:

- `BaselinePolicy` — deterministic "fill to `max_op` at fixed slot every day" (or similar simple rule). Comparator yardstick.
- `MILPPolicy(H)` — mixed-integer linear program over `48*H` binary variables. Objective: total electricity cost (+ optional startup costs). Hard constraints: pump operational constraints, **Planning Bounds**, optional terminal-level target. Tools: HiGHS / CBC / Gurobi (driver-pluggable).
- `RLPolicy` — produced by training inside the gym wrapper; at inference, uses the same `next_schedule` interface.

### 5.7 Trajectory and replay schema

A `Trajectory` is the per-slot record of an executed Episode. Serialised to JSON in the columnar layout fixed by SDR-004:

- One file per `Rollout` (multi-site grouped).
- `schema_version`, `experiment_id`, `rollout_id`, `start_iso`, `slot_duration_min`, `n_slots`.
- For each Site: `site_id`, `policy_id`, `config`, `valid` flag, pre-computed `summary`, and a `columns` object of parallel arrays (`level_end_m3`, `pump_<id>_on`, `demand_realised_m3`, `price_per_kwh`, `cost`, `under_supply_m3`, `overflow_m3`, `op_violation_m3`).

This file is the contract consumed by the JS replay app.

## 6. Control posture

| Aspect                | Decision                                                                  |
| --------------------- | ------------------------------------------------------------------------- |
| Within-day commitment | Open-loop. Schedule fixed for the Operating Day. (SDR-001 / ADR-0001)     |
| Day-boundary cadence  | Rolling. Policy re-invoked with realised level and updated forecasts.     |
| Planning Horizon `H`  | Policy-side parameter. v1 default `H = 1`; `H > 1` uses Forecasts.        |
| Uncertainty handling  | Deterministic plan against forecast within tighter Planning Bounds.       |
| Multi-day MPC         | Out of scope for v1. Future comparator under same harness (SDR-001).      |

## 7. Constraint and validity model

| Band              | Range                                              | Enforced by  | Violation outcome                    |
| ----------------- | -------------------------------------------------- | ------------ | ------------------------------------ |
| Physical Bounds   | `[0, capacity_m3]`                                 | Simulator    | `under_supply_m3` / `overflow_m3` event |
| Operational Bounds| `[min_op_m3, max_op_m3]`                           | Telemetry    | `op_violation_m3` event              |
| Planning Bounds   | `[min_op_m3 + δ_lo, max_op_m3 − δ_hi]`             | Optimiser    | Optimiser infeasibility              |

A **Valid Rollout** has zero events of all three kinds. Only Valid Rollouts are ranked by **Total Cost**. Invalid rollouts are reported but disqualified (SDR-008).

## 8. Evaluation framework

- **Evaluation report** is a fixed multi-metric structure: `{total_cost, valid, under_supply (count, m³), overflow (count, m³), op_violations (count, signed m³), pump_starts}`. Per-day breakdowns are derivable from the columns.
- **Training scalar** is private to each Policy. MILP uses `total_cost` with hard constraints; RL uses `−total_cost − λ·shaping(level) − λ·event_penalties` with a continuous level-based shaping term.
- **Comparison protocol**: same Source seeds and same initial level across all policies in a comparison; aggregate by mean/median Total Cost across N seeds, restricted to Valid Rollouts.

## 9. Out of scope for v1

- Multi-pump per Site (schema permits, not exercised).
- Networked / cascading Sites (explicit future migration with new ADR).
- Weather as an exogenous Source.
- Closed-loop / MPC re-planning within an Operating Day.
- Stochastic / robust optimisation formulations (deterministic + buffer is the v1 stance).
- Backlogged demand semantics.
- Learned (ML/DL) forecasters — interface supports them, no concrete implementation in v1.
- Live / streaming visualisation; Parquet/Arrow trajectory export.

## 10. Future extensions

The following are anticipated and the v1 design is shaped to absorb them without redesign:

- **Multi-pump per Site** — already a list in the schema; MILP iterates over pumps.
- **Multi-day MPC** — same Policy interface, larger optimisation, harness unchanged.
- **Networked Sites** — explicit migration; will warrant a new ADR redefining `simulate(...)` over a network.
- **Weather Source** — slot in upstream of Demand and Price Sources; consumers accept optional context.
- **Learned Forecasters** — ship behind the `Forecaster` interface; no consumer changes.

## 11. Governance

| Item                       | Where                                          |
| -------------------------- | ---------------------------------------------- |
| Domain glossary            | [`CONTEXT.md`](../CONTEXT.md)                  |
| Decision register          | [`docs/DDR.md`](./DDR.md)                      |
| Individual decision records| [`docs/adr/`](./adr/) (numbered ADRs)          |
| Solution design (this doc) | [`docs/SDD.md`](./SDD.md)                      |

Material changes to this document require a corresponding new SDR; existing SDRs are immutable once **Agreed** and may only be **Superseded**.
