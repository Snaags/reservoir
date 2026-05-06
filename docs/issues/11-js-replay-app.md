# JS replay app rendering Site level, pump, demand, price with validity banner

**Type:** HITL — design review of the UX (charting library, layout, controls) required before building
**Labels:** `needs-triage`
**Implements:** SDD §5.7 (Trajectory consumed by JS app); SDR-004 (the wire contract this app reads); [PRD](../prd-v1-pump-scheduling-platform.md) user stories 38, 39

## What to build

A small, static JS web app that loads a Trajectory JSON file (the SDR-004 columnar shape) and renders a per-Site replay of the Rollout for a non-technical audience.

Per Site, the app must show:

- Reservoir level over time (`level_end_m3` column), with the Operational Bounds rendered as horizontal reference lines.
- Pump on/off pattern (`pump_<id>_on` columns), one row per pump.
- Realised demand over time (`demand_realised_m3`).
- Realised electricity price over time (`price_per_kwh`).

A status banner at the top of each Site panel reflects the per-Site `valid` flag from the Trajectory's `summary` (green for valid, red for invalid, with the relevant event counts visible).

The app must refuse to render unsupported `schema_version` values, presenting a clear message rather than misrendering.

## HITL — design review

Before building, schedule a 30-minute UX review covering:

- Charting library choice (e.g., D3, Chart.js, lightweight custom canvas).
- Layout: per-Site stacked panels vs tabbed interface for multi-site files.
- Time-axis controls: zoom, pan, hover tooltips.
- Event annotation: how to indicate the slots where `under_supply_m3`, `overflow_m3`, or non-zero `op_violation_m3` occurred.
- Whether to surface `pump_starts` and per-day cost breakdowns in the panel.

## Acceptance criteria

- [ ] Loading a multi-site Trajectory file produced by Issue 09 renders one panel per Site, in the file's `sites[]` order.
- [ ] For each Site, the four time series above are visible and aligned on the slot axis.
- [ ] Validity banner reflects each Site's `valid` flag and surfaces the relevant event counts when invalid.
- [ ] Unsupported `schema_version` triggers a refuse-to-render message with the version range the app supports.
- [ ] App is fully static (HTML + JS, no server) and can be opened by double-clicking the entry HTML or via `python -m http.server` for local files.
- [ ] App tested against at least one valid Trajectory and one invalid Trajectory produced by earlier slices.

## Blocked by

[Issue 05](./05-rollout-evaluator.md) — RolloutEvaluator (the `valid` flag and `summary` the app reads).

## Notes

- The app is the consumer side of the SDR-004 wire contract. Field renames anywhere in the platform must bump `schema_version` and update this app, per ADR-0004.
- Live / streaming visualisation is explicitly out of scope (PRD §Out of Scope). This is a static replay viewer.
- Charting library choice is intentionally deferred to the HITL review — the JS app is small enough that a heavyweight choice would be disproportionate.
