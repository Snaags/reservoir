# Open-loop day-ahead commitment for pump scheduling

**Status:** accepted

The **Pump Schedule** is committed once per **Operating Day**, before the day begins, and is not revisable intra-day. We chose this over a closed-loop / MPC formulation that would re-plan as actual **Demand** is observed.

This is *intra-day* open-loop. Across days, **Policies** *are* re-invoked at day boundaries with the realised level — that is daily-cadence rolling-horizon control, not closed-loop control. The two are independent design knobs and we have only constrained the within-day one.

## Why

- Mirrors the real-world day-ahead **Electricity Price** market interface: prices arrive once, schedule is committed once.
- Drastically simpler simulator and policy API: a policy is a single function `(level, price_forecast, demand_forecast) -> 48-binary-vector`, not a stateful controller invoked per slot.
- Gives a clean, comparable benchmark across formulations (MILP vs RL): every policy gets the same one-shot information set.

## Consequences

- Schedules must be **robust to demand realisations** — there is no intra-day correction. The optimiser must build in slack against worst-plausible demand drift.
- Min/max **Reservoir** bounds must be sized to absorb realised-vs-forecast demand error over a full day.
- Cost will be strictly worse than an MPC oracle; the gap quantifies the value of closed-loop control and is itself a useful experimental output.

## Revisit when

- We want to quantify the value of closed-loop control (run an MPC variant as a comparator).
- Empirical demand error is large enough that open-loop schedules frequently violate bounds.
- We move to multi-reservoir networks where coupling makes day-ahead robust scheduling intractable.
