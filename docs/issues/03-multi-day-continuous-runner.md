# EpisodeRunner spans multiple Operating Days with continuous level

**Type:** AFK
**Labels:** `needs-triage`
**Implements:** SDD §5.5, §6 (control posture); SDR-001, SDR-012; [PRD](../prd-v1-pump-scheduling-platform.md) user stories 30, 31

## What to build

Extend the `EpisodeRunner` from Issue 01 so that a single rollout spans `N` Operating Days with **no level reset between days** and produces a single Trajectory containing `48*N` slots.

- `EpisodeRunner` accepts an `n_days` parameter (or equivalent length spec).
- At each day boundary, the runner calls `Policy.next_schedule(...)` exactly once with the realised current level and the next day's data, then executes that day via `simulate(...)`.
- Per-day Trajectories are stitched into a single multi-day Trajectory; the level at the start of day `k+1` equals the level at the end of day `k`.
- The CLI exposes a `--days N` option.
- Policy continues to commit a fixed 48-slot schedule per day with no intra-day revision (SDR-001).

This slice does **not** introduce the `EvaluationRolloutConfig` or `TrainingEpisodeConfig` taxonomy — that lands in Issue 10 alongside the gym wrapper. Here we only build the underlying capability.

## Acceptance criteria

- [ ] CLI accepts `--days N` and produces a Trajectory file with `n_slots == 48 * N`.
- [ ] For any pair of consecutive days `k`, `k+1`: `level_end_m3` at the last slot of day `k` equals `level_end_m3` at the slot before the first action of day `k+1`. (No reset.)
- [ ] `Policy.next_schedule` is called exactly `N` times per Rollout.
- [ ] Per-day demand and price arrays are sourced from the configured `Source` over the contiguous slot range; no overlap or gap.
- [ ] A 7-day smoke run round-trips through `TrajectoryIO` (write, read, compare).
- [ ] Existing one-day behaviour is unchanged when `--days 1` is supplied.

## Blocked by

[Issue 01](./01-tracer-bullet-baseline-rollout.md) — Tracer bullet.

## Notes

- Per the PRD, the EpisodeRunner's I/O must remain serialisable so that v2 can hoist it into a separate process for parallel rollouts. This slice should not introduce shared-mutable-state between the runner and its caller.
- The PRD's "6–12 months, no reset" framing is the eventual target; this slice does not need to run that long, but its design must support it without further changes.
