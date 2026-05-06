# MILPPolicy supports Planning Horizon H>1

**Type:** AFK
**Labels:** `needs-triage`
**Implements:** SDD §6 (control posture); SDR-012; [PRD](../prd-v1-pump-scheduling-platform.md) user story 24

## What to build

Generalise `MILPPolicy` to support a Planning Horizon `H ≥ 1`. For `H > 1`, the optimisation spans `48 * H` Time Slots, using the *known* day-1 prices and a `Forecaster` for prices and demand on days 2..H. Only the day-1 schedule is committed back to the `EpisodeRunner`; the days 2..H portion of the optimal solution is discarded and re-computed at the next day boundary.

This realises the daily-cadence rolling-horizon control posture from SDR-012 in its multi-day form.

## Acceptance criteria

- [ ] `MILPPolicy(H=N)` accepts a horizon parameter; `H=1` reproduces Issue 06 behaviour byte-for-byte.
- [ ] For `H > 1`, the policy consults the configured `Forecaster` for demand and price values for days 2..H; it does not consult the underlying `Source`.
- [ ] `Policy.next_schedule(...)` returns a 48-slot schedule for day 1 only, regardless of the value of `H`.
- [ ] On a constructed test case where day-3 prices are markedly cheap (and day-1, day-2 prices are uniform), `MILPPolicy(H=3)` produces a Trajectory with strictly less day-1 pumping than `MILPPolicy(H=1)` on the same realisation.
- [ ] CLI exposes `--milp-horizon N` (or equivalent).
- [ ] Solver runtime is reasonable for `H = 3` and `H = 7` on a single Site (no specific time bound; verified by smoke run).

## Blocked by

[Issue 06](./06-milp-policy-h1.md) — MILPPolicy with HiGHS backend.

## Notes

- Pump operational constraints from Issue 07 should still apply across the full `48 * H` horizon when configured, not just within day 1.
- Forecast quality limits the value of `H > 1`. The PerfectForecaster from Issue 04 is the upper-bound case; NoisyForecaster (or a learned forecaster, future) is the realistic case.
- Optional: the per-day MILP could warm-start from the previous day's solution to speed up `H > 1`. This was discussed in the Issue 06 HITL review; defer to that decision.
