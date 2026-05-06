# Forecaster interface plus Perfect, Noisy, and Climatological implementations

**Type:** AFK
**Labels:** `needs-triage`
**Implements:** SDD §5.3; SDR-003; [PRD](../prd-v1-pump-scheduling-platform.md) user stories 6, 7, 8, 9, 18

## What to build

Introduce the `Forecaster` type as a sibling-but-strictly-distinct concept to `Source`. Wire it into the `Policy` interface so that policies consume forecasts, not source truth, by construction.

Concrete implementations in this slice:

- `PerfectForecaster` — returns the corresponding `Source`'s realisation for the requested span (oracle).
- `NoisyForecaster(σ)` — returns truth + i.i.d. Gaussian noise with configurable σ.
- `ClimatologicalForecaster` — returns the noise-free mean profile from a `DemandSourceConfig` (or analogue for price).

`Policy.next_schedule(...)` is updated to receive `demand_forecast` and `price_forecast` produced by Forecasters, not Sources directly. The default Forecaster pair for v1 is `ClimatologicalForecaster` for demand and `PerfectForecaster` for price (since day-1 prices are by assumption known exactly day-ahead).

## Acceptance criteria

- [ ] A `Forecaster` interface exists with a single method to produce a Forecast over a horizon, distinct from `Source`'s `realise(...)`.
- [ ] `PerfectForecaster`, `NoisyForecaster`, and `ClimatologicalForecaster` implementations exist for both demand and price.
- [ ] `Policy.next_schedule(...)` accepts demand and price forecasts as inputs; existing `BaselinePolicy` is updated to consume them (or ignore them gracefully — Baseline does not depend on forecasts).
- [ ] CLI supports selecting demand and price Forecasters by name; the default pair is `ClimatologicalForecaster` for demand and `PerfectForecaster` for price.
- [ ] Same `Source` seed, three different Forecaster choices ⇒ three different Trajectories (demonstrated via diff of output files).
- [ ] Forecaster never shares mutable state with its corresponding Source (no aliasing of realised arrays).

## Blocked by

[Issue 01](./01-tracer-bullet-baseline-rollout.md) — Tracer bullet.

## Notes

- The `NoisyForecaster` σ is an experimental knob, not a domain truth. Document it as a hyperparameter in the CLI.
- Hooks for arbitrary statistical / ML / DL forecasters are preserved by the interface but no concrete learned forecaster ships in v1.
- Tests for Forecasters are out of scope per the PRD's minimum-viable test policy.
