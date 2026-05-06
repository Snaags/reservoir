# Pure simulator function as the single source of physics truth

**Status:** accepted

The world model is a pure function `simulate(schedule, demand_trace, initial_level, config) -> Trajectory`. RL code accesses it through a thin gym `Env` wrapper; optimal-control code calls it directly without going through gym.

## Why

- Exactly one implementation of reservoir physics. Eliminates the worst class of bug in this kind of project: physics drift between an optimal-control evaluator and an RL environment.
- Optimal-control code (MILP / robust / stochastic formulations) reasons about `ReservoirConfig` constants directly and does not need a stateful `reset`/`step` lifecycle.
- Under the open-loop ADR-0001, an RL "episode" is one **Operating Day** with one action (the 48-binary **Pump Schedule**). Wrapping a one-shot episode in a gym Env is intrinsically thin; making it the *core* would over-shape the API.
- The `Trajectory` artefact returned by `simulate(...)` is the canonical form for cost evaluation, RL reward, JSON export to the JS replay app, and unit-test fixtures — one type, used everywhere.

## Consequences

- A change to physics requires a single edit and is observed identically by every consumer.
- The gym wrapper carries no logic beyond `simulate(...)` invocation and observation/reward shaping; it can be deleted and rebuilt cheaply.
- If ADR-0001 is revisited (closed-loop / MPC), the pure simulator can be invoked slot-by-slot just as easily as day-by-day; only the wrapper grows.

## Revisit when

- We need vectorised batched simulation (e.g., scenario-based stochastic optimisation with thousands of demand traces) — may justify a JAX/Numpy-vectorised core alongside the scalar one, but kept behind the same interface.
- Multi-reservoir networks introduce coupling that breaks the "one schedule, one trajectory" shape.
