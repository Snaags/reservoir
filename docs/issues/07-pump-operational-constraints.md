# Pump operational constraints in MILPPolicy

**Type:** AFK
**Labels:** `needs-triage`
**Implements:** SDD §5.1 (PumpConfig fields), §5.6 (Policies); SDR-010; [PRD](../prd-v1-pump-scheduling-platform.md) user story 22

## What to build

Extend `MILPPolicy` (Issue 06) so that the four chatter-mitigation fields on `PumpConfig` are honoured by the MILP:

- `startup_cost: float` — added to the objective for each off→on transition.
- `min_up_slots: int` — once on, pump must remain on for at least this many slots.
- `min_down_slots: int` — once off, pump must remain off for at least this many slots.
- `max_starts_per_day: int | None` — total off→on transitions per Operating Day capped at this value.

All four must default to "no effect" (`startup_cost=0.0`, `min_up_slots=1`, `min_down_slots=1`, `max_starts_per_day=None`) so an unmodified config produces a schedule byte-identical to Issue 06.

## Acceptance criteria

- [ ] Setting `min_up_slots = 4` in `PumpConfig` produces schedules where every contiguous on-run is at least 4 slots long, on every Operating Day in the rollout.
- [ ] Setting `min_down_slots = 4` produces off-runs of at least 4 slots, on every Operating Day.
- [ ] Setting `startup_cost > 0` reduces the number of off→on transitions vs the same problem with `startup_cost = 0`, on identical demand and price realisations (verified by counting `pump_starts` in the summary).
- [ ] Setting `max_starts_per_day = K` caps `pump_starts` at `K * n_days` across the rollout.
- [ ] All-default configuration produces a Trajectory file byte-identical to Issue 06 on the same seed.
- [ ] Constraints can be combined; e.g. `min_up_slots = 3` and `startup_cost = 5.0` together produce a schedule that respects both.

## Blocked by

[Issue 06](./06-milp-policy-h1.md) — MILPPolicy with HiGHS backend.

## Notes

- The encoding of min-up / min-down constraints in MILP is standard from unit-commitment literature; the choice (e.g., transition-variable form vs aggregate-window form) should match what the Issue 06 review settled on.
- These constraints apply per-pump; multi-pump Sites (deferred per SDR-019) will compose pumps independently.
