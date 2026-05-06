# Gym Env wrapper with EvaluationRolloutConfig and TrainingEpisodeConfig

**Type:** AFK
**Labels:** `needs-triage`
**Implements:** SDD §5.5 (Gym wrapper); SDR-002 (thin wrapper), SDR-013 (Episode taxonomy); [PRD](../prd-v1-pump-scheduling-platform.md) user stories 14, 15, 16, 17

## What to build

Add a thin `gym.Env` wrapper over `simulate(...)` and the `EpisodeRunner`. The wrapper carries no physics; it adapts the runner's call shape to the gym `reset` / `step` lifecycle and applies RL-only reward shaping.

Two named `EpisodeConfig` species, both running on the same wrapper:

- **`EvaluationRolloutConfig`** — long, no inter-day reset, single sampled initial level, configured length of weeks-to-months. Reproduces what Issues 03 and 09 produce via the direct `EpisodeRunner` path.
- **`TrainingEpisodeConfig`** — RL-only. Configurable shorter length, sampled initial-level distribution, free reset between consecutive episodes, configurable truncation policy.

Reward in v1: `−total_cost` per slot (or per day, depending on step granularity). Continuous level shaping and event penalties are stubbed at zero — they can be turned on when an `RLPolicy` arrives, which is post-v1.

## Acceptance criteria

- [ ] A `gym.Env` wrapper exists with `reset()` and `step()`; under v1's open-loop posture (SDR-001), an Operating Day is the natural step granularity (one `step()` per day, action = 48-binary schedule).
- [ ] `EvaluationRolloutConfig` and `TrainingEpisodeConfig` are concrete `EpisodeConfig` instances on the same wrapper.
- [ ] Running an `EvaluationRolloutConfig` episode through the wrapper produces a Trajectory equivalent (column-for-column) to running the same `SiteConfig`, `Source`s, `Forecaster`s, `Policy`, and seed through the direct `EpisodeRunner` path.
- [ ] `TrainingEpisodeConfig` exposes configurable length, initial-level distribution (e.g., uniform on a range), and reset behaviour.
- [ ] No physics live in the wrapper: all level dynamics, event detection, and cost calculation happen inside `simulate(...)`.
- [ ] Importing the gym wrapper module never causes `simulate(...)`, `Source`, `Forecaster`, `Policy`, `EpisodeRunner`, `TrajectoryIO`, or `RolloutEvaluator` modules to import gym; the dependency goes one way only.
- [ ] Smoke test: `env.reset()` followed by `env.step(action)` runs to completion and returns sensible obs / reward / done / info.

## Blocked by

[Issue 01](./01-tracer-bullet-baseline-rollout.md) — Tracer bullet (provides `simulate(...)` and `EpisodeRunner`).

## Notes

- The shaped reward for an actual `RLPolicy` (continuous level-distance shaping plus event penalties from SDR-008) is intentionally deferred. The wrapper exposes the hooks; the coefficients land with the first RL slice in a post-v1 PRD.
- One-step-per-day episodes are unusual for gym but consistent with the open-loop ADR. Per-slot stepping would imply a closed-loop policy, which is out of scope (SDR-022, rejected).
- The `EvaluationRolloutConfig` is the canonical Evaluation Rollout construct from SDR-013; this slice is where that named species first lands in code.
