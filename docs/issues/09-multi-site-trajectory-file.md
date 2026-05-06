# Multi-site grouped Trajectory file

**Type:** AFK
**Labels:** `needs-triage`
**Implements:** SDD §5.7 (Trajectory and replay schema), §11; SDR-004, SDR-011 (independent Sites); [PRD](../prd-v1-pump-scheduling-platform.md) user stories 41, 44, 45

## What to build

Allow a single Rollout to include multiple **independent** Sites. The `EpisodeRunner` runs each Site through its own `Policy` instance against its own `DemandSource` and a shared `PriceSource`. The resulting multi-site Rollout serialises to **one** Trajectory file, with one entry per Site under the top-level `sites[]` array.

Per SDR-011, Sites are strictly independent in v1: no shared level state, no cross-site flow, no shared Pump. They differ only in (potentially) different `SiteConfig`, different `DemandSource` instances, and different `Policy` instances; the `PriceSource` may be shared if desired since electricity prices are typically site-agnostic at a given grid location.

## Acceptance criteria

- [ ] CLI accepts a multi-site experiment configuration that lists N Sites, each with its own `SiteConfig`, `DemandSource`, and `Policy`.
- [ ] Running a 7-day rollout with 3 Sites produces exactly **one** Trajectory file with 3 entries under `sites[]`, in the order specified by the experiment configuration.
- [ ] Each entry in `sites[]` carries its own resolved `site_id`, `policy_id`, `config`, `summary`, `valid` flag, and `columns` (including per-pump `pump_<id>_on` columns).
- [ ] Top-level metadata (`schema_version`, `experiment_id`, `rollout_id`, `start_iso`, `slot_duration_min`, `n_slots`) is shared across the file and consistent with each Site's columns.
- [ ] File round-trips through `TrajectoryIO`.
- [ ] Sites' levels and per-pump states are strictly independent: a perturbation to one Site's `DemandSource` seed changes only that Site's columns and summary, not any other Site's.

## Blocked by

[Issue 03](./03-multi-day-continuous-runner.md) — Multi-day continuous runner.

## Notes

- Per SDR-015 (open), the default Policy organisation is one Policy instance per Site. This slice does not introduce a "shared multi-site Policy" concept; that is a future decision.
- The shared `PriceSource` across Sites is a convenience, not a requirement of the schema. Sites with different price grids should each get their own `PriceSource`.
- Networked / cascading Sites are explicitly out of scope (SDR-020); this slice exists to make multi-site experiments feasible without introducing coupling.
