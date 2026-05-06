# Sources produce truth; Forecasters produce policy inputs

**Status:** accepted

Every exogenous signal — **Demand**, **Electricity Price**, and (optional, future) **Weather** — is modelled by **two distinct types**: a `Source` that produces *realised* values consumed by the simulator, and a `Forecaster` that produces a **Forecast** consumed by the **Policy**. They are never the same object and never share state.

## Why

- Lets us ablate **policy quality** and **forecast quality** as orthogonal experimental axes. "Good MILP, bad forecast" and "bad MILP, good forecast" are both meaningful runs and yield different lessons.
- Makes the *perfect oracle* policy fall out for free as `Forecaster = look at the Source`. No special-casing.
- Replaces the synthetic `Source` with a file-replay `Source` without touching the **Policy** or **Forecaster**, and vice versa.
- Hosts arbitrary learned forecasters (statistical, ML, deep learning) behind a stable interface — important for the optimal-control track, where forecast fidelity is itself a research question.

## Naming

The canonical noun is **`Source`**. The word "Generator" appears in early discussion as an informal alias and is permitted in conversation, but does not appear in code symbols (collides with Python iterator generators and ML generative models).

## Considered and rejected

- **Single combined type** (`DemandModel` produces both truth and forecast) — couples two concerns; impossible to swap forecast quality without breaking the realisation pipeline.
- **Forecast as `Source.realised + noise(t)`** — works for trivial noisy forecasters but cannot host learned models or seasonal climatologies; pushes branching logic into every consumer.
- **Policy sees realised demand directly** — implicit perfect-forecast assumption; produces optimistic results that don't survive contact with reality.

## Consequences

- Two interfaces per exogenous signal must be maintained in lockstep on shape (units, time resolution, tensor layout).
- Tests must cover the case where `Source` and `Forecaster` disagree — this is the *normal* case, not an edge case.

## Revisit when

- We introduce learned forecasters that need access to features not currently on the `Source` interface (e.g., upstream **Weather** state) — the `Forecaster` API may need a context object rather than just a horizon.
