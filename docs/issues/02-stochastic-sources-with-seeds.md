# Stochastic DemandSource and PriceSource with seed-determinism

**Type:** AFK
**Labels:** `needs-triage`
**Implements:** SDD §5.2; SDR-003 (Source side); [PRD](../prd-v1-pump-scheduling-platform.md) user stories 3, 4, 5, 43

## What to build

Replace the constant `DemandSource` and `PriceSource` from Issue 01 with parameterised stochastic implementations that take an explicit seed and produce reproducible per-slot arrays.

- `StochasticDemandSource` — fixed intra-day profile `μ(slot)` (48 numbers) × weekday/weekend factor × i.i.d. lognormal noise per slot. Configured via a `DemandSourceConfig`.
- `StochasticPriceSource` — configurable per-slot price profile + i.i.d. Gaussian noise (or similar). Configured via a `PriceSourceConfig`.
- Each Source takes a seed; the `realise(start, n_slots, context) -> ndarray` interface is unchanged from Issue 01.
- The CLI gains a `--seed` option threaded through to both Sources.

The constant Sources from Issue 01 remain available (rename to e.g. `ConstantDemandSource`, `ConstantPriceSource`) so existing tests and smoke runs keep working.

## Acceptance criteria

- [ ] `StochasticDemandSource(config, seed).realise(...)` produces a deterministic per-slot m³ array given the same `(config, seed, start, n_slots)`.
- [ ] `StochasticPriceSource(config, seed).realise(...)` produces a deterministic per-slot price array given the same `(config, seed, start, n_slots)`.
- [ ] Identical seed + identical `SiteConfig` + identical Policy ⇒ byte-identical Trajectory file (verified by running the CLI twice and diffing the output).
- [ ] Different seeds produce different Trajectories.
- [ ] CLI exposes `--seed <int>` and threads it through both Sources.
- [ ] `DemandSourceConfig` and `PriceSourceConfig` carry their distribution parameters (profile vector, weekend factor, noise σ, etc.) with explicit unit suffixes.

## Blocked by

[Issue 01](./01-tracer-bullet-baseline-rollout.md) — Tracer bullet.

## Notes

- The replay-from-file Source variants are **not** required by this slice. Stochastic-only is enough until historical data needs to be loaded; that variant can land alongside real data.
- Noise distribution choices (lognormal demand, Gaussian price) are defaults; both Configs should expose enough knobs that alternatives can be experimented with later.
- Per SDR-003, these Sources must remain strictly distinct from any Forecaster (Issue 04). They never share state.
