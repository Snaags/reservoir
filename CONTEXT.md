# Reservoir Pump Scheduling

Optimisation of pump schedules for water reservoirs to minimise electricity cost while keeping water level within operational bounds, given uncertain demand.

## Language

**Site**:
The unit of optimisation: one **Reservoir** plus an ordered list of one or more **Pumps** that fill it. In v1 every **Site** has exactly one **Pump**, but the schema accepts `list[Pump]` so a pump bank is a config change rather than a code change. **Sites** are independent in v1; networking (cascade, shared pumps) is an explicit future migration.
_Avoid_: Asset (overused), station

**Reservoir**:
The body of stored water within a **Site**, with a level bounded by **Physical**, **Operational**, and **Planning** **Bounds**. Carries no pumps directly — those belong to the parent **Site**.
_Avoid_: Dam, tank, pond

**Pump**:
The electrically-powered asset that lifts water into the **Site**'s **Reservoir**, consuming electricity at a per-interval **Electricity Price** when on. A **Site** may have many; in v1, exactly one. Configurable operational constraints (`startup_cost`, `min_up_slots`, `min_down_slots`, `max_starts_per_day`) discourage on/off chatter; all default to "no effect" in v1.
_Avoid_: Pump station (informal), filler

**Chatter**:
A **Pump Schedule** that switches a **Pump** on and off across adjacent or near-adjacent **Time Slots** more often than physical pump tolerance allows. Avoided via **Pump** operational constraints.
_Avoid_: Cycling (overloaded; "cycle" can also mean a full day pattern)

**Demand**:
The exogenous, uncertain water draw from a **Site** (drawn against its **Reservoir**'s level) over time, driven by downstream consumption.
_Avoid_: Drain, usage, offtake (unless contextualised)

**Time Slot**:
A 30-minute interval. The atomic unit of both **Electricity Price** and **Pump Schedule** decisions. A day contains 48 slots.
_Avoid_: Period, step, tick

**Electricity Price**:
The £/kWh (or equivalent) price for one **Time Slot**, known one day ahead for the entire next day.
_Avoid_: Cost, tariff, rate

**Pump Schedule**:
A vector of binary on/off decisions, one per **Time Slot**, for a given **Pump**. When on, the **Pump** delivers a fixed flow rate `q` (m³/h) and consumes a fixed power `P` (kW). Committed once per day, ahead of the operating day, and **not revisable** intra-day (open-loop).
_Avoid_: Plan, programme, dispatch

**Operating Day**:
The 24-hour window (48 **Time Slots**) over which a committed **Pump Schedule** is executed. The policy is invoked exactly once, before the **Operating Day** begins.
_Avoid_: Run, episode (reserve "episode" for RL terminology)

**Physical Bounds**:
The hard, real-world capacity range `[0, capacity]` of a **Reservoir**. The simulator clips level at these bounds. Hitting `0` produces an **Under-supply** event; hitting `capacity` produces an **Overflow** event.
_Avoid_: Hard bounds (ambiguous), limits

**Operational Bounds**:
The governance/regulatory range `[min_op, max_op]` (with `0 < min_op < max_op < capacity`) within which the **Reservoir** *should* operate. Crossing them is a recorded **Op-Bound Violation**, not a physical event.
_Avoid_: Soft bounds, target band

**Planning Bounds**:
The inner range `[min_op + δ_lo, max_op − δ_hi]` used *only* by the optimiser to leave headroom for **Demand** forecast error under open-loop commitment. Invisible to the simulator. `δ` defaults to 0.
_Avoid_: Buffer, safety zone (use only as descriptive prose)

**Under-supply**:
A **Time Slot** event where realised **Demand** exceeds available water; recorded as a non-negative m³ magnitude of unmet demand. Unmet demand is **lost** — it is not carried into subsequent **Time Slots**, preserving the Markov property of the system.
_Avoid_: Shortage, deficit

**Overflow**:
A **Time Slot** event where pump inflow plus current level would exceed `capacity`; recorded as a non-negative m³ magnitude of spilled water.
_Avoid_: Spill, waste

**Op-Bound Violation**:
A **Time Slot** event where the realised level falls outside `[min_op, max_op]`; recorded as a signed magnitude (negative below `min_op`, positive above `max_op`).
_Avoid_: Breach (reserved colloquially)

**Trajectory**:
The full per-slot record of an executed span (one or many **Operating Days**): level, pump state, realised demand, electricity cost, and the three event signals (**Under-supply**, **Overflow**, **Op-Bound Violation**). Source artefact for cost evaluation, RL reward computation, and replay visualisation.
_Avoid_: Rollout (use this strictly for multi-day Policy evaluations)

**Valid Rollout**:
A **Rollout** with zero **Op-Bound Violations**, zero **Under-supply** events, and zero **Overflow** events. Only **Valid Rollouts** are ranked by **Total Cost**; invalid ones are reported but disqualified.
_Avoid_: Successful rollout (subjective)

**Total Cost**:
The sum of per-slot electricity cost over a **Rollout**, plus per-pump **startup costs** when configured. The headline ranking metric, but only meaningful for **Valid Rollouts**.
_Avoid_: Reward (RL-flavoured), score

**Training Scalar**:
A per-**Policy** internal optimisation target, distinct from **Total Cost**. MILP **Policies** use `Total Cost` directly, with **Operational Bounds** as hard constraints. RL **Policies** use a shaped scalar: `−Total Cost − λ·shaping(level) − λ·event_penalties`, where the shaping is a continuous function of distance to **Operational Bounds**. The **Training Scalar** never appears in evaluation.
_Avoid_: Loss (overloaded), reward (use only inside the RL wrapper)

**Policy**:
Anything that maps `(current_level, known_day1_prices, forecasts_for_days_2..H, config) -> Pump Schedule` for the next **Operating Day**. Includes MILP optimisers, RL policies, and naive **Baseline Policies**.
_Avoid_: Controller (informal synonym only), agent

**Baseline Policy**:
A simple, deterministic **Policy** used as a comparator — e.g., "fill to `max_op` at a fixed slot every day". The yardstick all other policies are evaluated against.
_Avoid_: Default policy, heuristic

**Planning Horizon (H)**:
The number of future **Operating Days** a **Policy** considers when producing tomorrow's **Pump Schedule**. `H = 1` uses only tomorrow's known prices; `H > 1` uses forecasts for days 2..H. Only day 1 is committed; days 2..H are throwaway lookahead, recomputed at the next day boundary.
_Avoid_: Lookahead, window (informal)

**Episode**:
A bounded run of the simulator with a configured length, initial level, and reset policy. The genus that **Evaluation Rollouts** and **Training Episodes** specialise. All **Episodes** are produced by the same environment / pure simulator; only their `EpisodeConfig` differs.
_Avoid_: Run (too generic)

**Evaluation Rollout** (alias: **Rollout**):
The canonical benchmark **Episode**: 6–12 months long, single sampled initial level, **no inter-day reset**, level evolves continuously across **Operating Days**. The unit of policy comparison and the sole input to **Valid Rollout** / **Total Cost** judgements.
_Avoid_: Eval run

**Training Episode**:
An RL-only **Episode** configured for sample-efficient learning: typically days to weeks long, with a sampled starting level drawn from a configurable distribution, optional truncation, and full freedom to reset between successive episodes. Never used for evaluation.
_Avoid_: Training rollout (collides with **Evaluation Rollout**)

**Forecast**:
A best-estimate trajectory of future **Demand** or **Electricity Price**, used by a **Policy** when `H > 1`. Distinct from the *known* day-ahead price vector.
_Avoid_: Prediction (interchangeable but pick one)

**Source**:
An interface that produces realised values of an exogenous signal — **Demand**, **Electricity Price**, and (optionally, future) **Weather** — over a span of **Time Slots**. Two implementations per signal: a parameterised stochastic version (config-driven, `.calculate(day_of_week, month_of_year, ...)`) and a replay version (file-driven). The simulator does not care which is in use.
_Avoid_: Generator (informal alias only — collides with Python iterators and ML generative models)

**Forecaster**:
An interface that produces a **Forecast** of an exogenous signal for the **Policy**'s **Planning Horizon**. Strictly distinct from the corresponding **Source**. Implementations include `PerfectForecaster` (oracle), `NoisyForecaster(σ)` (truth + Gaussian noise), `ClimatologicalForecaster` (mean profile), and arbitrary learned models.
_Avoid_: Predictor

**Weather** (optional, future):
An upstream exogenous signal that may drive both **Demand** (e.g., temperature) and **Electricity Price** (e.g., solar/wind generation). When present, modelled by its own **Source** consumed by the others. Not part of v1.
_Avoid_: Climate (broader)

## Relationships

- A **Site** owns exactly one **Reservoir** and `>= 1` **Pumps** (v1: exactly one).
- The **Reservoir**'s level evolves as: total inflow from the **Site**'s active **Pumps** minus **Demand**, bounded by min/max.
- **Sites** are independent in v1: no flow, demand, or pump is shared between two **Sites**.
- A **Pump Schedule** spans 48 **Time Slots** for a single operating day.
- An **Evaluation Rollout** spans many **Operating Days** with no level reset between them; a **Training Episode** may be much shorter and may reset.
- A **Policy** is invoked once per day boundary; within an **Operating Day** the schedule is fixed (open-loop, ADR-0001).
- Bounds nest: **Planning Bounds** ⊆ **Operational Bounds** ⊆ **Physical Bounds**.
- The simulator only enforces **Physical Bounds**; **Operational Bounds** and **Planning Bounds** are policy-side constructs surfaced via telemetry.
- "Dam" is informal project shorthand only and does not appear in domain code or model variables.

## Flagged ambiguities

- The original plan used "dam" and "reservoir" interchangeably — resolved: **Reservoir** is canonical, "dam" is informal only.
- "demain" in the plan is a typo for **Demand**.
