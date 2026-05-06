# Issues — v1 Pump Scheduling Platform

Generated from [`../prd-v1-pump-scheduling-platform.md`](../prd-v1-pump-scheduling-platform.md) using the tracer-bullet vertical-slice approach. Each issue is independently grabbable; dependencies are stated explicitly.

All issues carry the `needs-triage` label until a tracker is configured and they are imported.

## Index

| # | File | Title | Type | Blocked by |
|---|---|---|---|---|
| 01 | [`01-tracer-bullet-baseline-rollout.md`](./01-tracer-bullet-baseline-rollout.md) | Tracer bullet — minimal one-day Baseline rollout writes a Trajectory file | AFK | None |
| 02 | [`02-stochastic-sources-with-seeds.md`](./02-stochastic-sources-with-seeds.md) | Stochastic DemandSource and PriceSource with seed-determinism | AFK | 01 |
| 03 | [`03-multi-day-continuous-runner.md`](./03-multi-day-continuous-runner.md) | EpisodeRunner spans multiple Operating Days with continuous level | AFK | 01 |
| 04 | [`04-forecaster-interface.md`](./04-forecaster-interface.md) | Forecaster interface plus Perfect, Noisy, and Climatological implementations | AFK | 01 |
| 05 | [`05-rollout-evaluator.md`](./05-rollout-evaluator.md) | RolloutEvaluator applies validity gate and computes multi-metric summary | AFK | 01 |
| 06 | [`06-milp-policy-h1.md`](./06-milp-policy-h1.md) | MILPPolicy with HiGHS backend, Planning Horizon H=1, Planning Bounds | HITL | 01, 04, 05 |
| 07 | [`07-pump-operational-constraints.md`](./07-pump-operational-constraints.md) | Pump operational constraints in MILPPolicy | AFK | 06 |
| 08 | [`08-milp-multi-day-horizon.md`](./08-milp-multi-day-horizon.md) | MILPPolicy supports Planning Horizon H>1 | AFK | 06 |
| 09 | [`09-multi-site-trajectory-file.md`](./09-multi-site-trajectory-file.md) | Multi-site grouped Trajectory file | AFK | 03 |
| 10 | [`10-gym-env-wrapper.md`](./10-gym-env-wrapper.md) | Gym Env wrapper with EvaluationRolloutConfig and TrainingEpisodeConfig | AFK | 01 |
| 11 | [`11-js-replay-app.md`](./11-js-replay-app.md) | JS replay app rendering Site level, pump, demand, price with validity banner | HITL | 05 |

## Dependency graph

```
                          ┌────── 01 (tracer bullet) ──────┐
                          │                                │
            ┌───────┬─────┼──────┬───────┬─────────────────┘
            ▼       ▼     ▼      ▼       ▼
           02      03    04     05      10
                   │            │
                   ▼            ├──┐
                  09            │  │
                                ▼  ▼
                              06 (HITL)
                              │  │
                       ┌──────┘  └──────┐
                       ▼                ▼
                       07               08
                                
                       11 (HITL) ◀── 05
```

## Conventions

- **AFK** — implementable and mergeable without human interaction.
- **HITL** — requires a human design / architecture review before merging.
- Issues are written in dependency order in the index; each cites the SDD section and SDRs it implements so reviewers can check work against the agreed design.
