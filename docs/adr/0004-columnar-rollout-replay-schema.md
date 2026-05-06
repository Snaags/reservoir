# Columnar JSON replay schema, one file per Rollout

**Status:** accepted

A **Rollout** is serialised to a single JSON file with a columnar layout per **Site**: top-level metadata (`schema_version`, `experiment_id`, `rollout_id`, `start_iso`, `slot_duration_min`, `n_slots`), and a `sites` array where each site carries its `config`, pre-computed `summary`, `valid` flag, and a `columns` object mapping field names (with units) to parallel arrays of length `n_slots`.

## Why

- One file per **Rollout** keeps the file count manageable (year-long rollout × 5 sites = ~1 file of 1–3 MB) — important because experiments fan out across policies, seeds, and configurations.
- Columnar layout drops the per-slot key repetition that list-of-objects pays at every slot; arrays plug directly into JS charting libraries without index-juggling.
- Units are encoded in field names (`_m3`, `_kwh`, `_kw`) to make unit-confusion bugs impossible at the wire boundary.
- `schema_version` from day one gives the JS app a refusal hatch instead of silent misrender.
- Pre-computed `summary` and top-level `valid` flag let the visualiser render a status banner and headline metrics without scanning columns.

## Considered and rejected

- **List-of-objects per slot** — clearer for ad-hoc reading but ~3× larger and slower to chart; readability is a JSON viewer concern, not a wire-format concern.
- **One file per (Site, Policy, Rollout)** — proliferates files for multi-site experiments without a corresponding compression benefit.
- **All rollouts of an experiment in one file** — convenient for comparison but couples experiment scope to file boundaries; rollouts may be added incrementally.
- **Parquet / Arrow** — best for very large or programmatic-only consumption, but introduces JS reader complexity inappropriate for a "small JS web app".

## Consequences

- The JS replay app may rely on stable field names; renames require a `schema_version` bump and a migration step.
- Per-pump telemetry is encoded as `pump_<pump_id>_on` columns, which lets multi-pump sites land without a schema change.
- Implicit time axis (`start_iso + index * slot_duration_min`) saves a column but means the JS app must compute timestamps; acceptable trade.

## Revisit when

- A single Rollout file approaches sizes that browsers can't load comfortably (~50 MB+).
- A genuine streaming use case appears (live dashboard during long simulations).
- Programmatic-only consumers dominate over the JS app, justifying Parquet alongside JSON.
