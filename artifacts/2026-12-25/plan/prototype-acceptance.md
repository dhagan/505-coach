# One-race prototype acceptance
Approved to proceed incrementally. No claim of completed implementation.
| Test | Fixture | Expected |
|---|---|---|
| Ingestion | Unsorted fixes, duplicate timestamps, invalid coordinates | Stable source ordinals, deterministic sorting, explicit rejection log |
| Gaps | Two fixes separated by unsupported interval | No interpolated event or loss across gap |
| Cohorts | Published standings and missing GPS for a top-15 finisher | Retain official membership, report missing coverage |
| Gate | Synthetic moving gate and known crossing | Correct crossing within sampling tolerance; ambiguous case flagged |
| Maneuver | Synthetic tack with known entry and recovery | Ordered nonoverlapping phases, evidence IDs |
| Loss accounting | Matched progress intervals | Segment losses sum to leg delta within declared numerical tolerance; residual explicit |
| Wind | Contradictory fleet courses | Unknown or low-confidence estimate, never fabricated true wind speed |
| UI | Select maneuver in chart | Map and evidence panel select same event |
| Reproducibility | Same inputs/config/revision | Identical analytical outputs excluding runtime metadata |
## First vertical slice
Ingest one race, normalize fixes, show synchronized ground-speed and track replay, expose source lineage and gaps. Then add official cohorts and event detection. No dependency on legacy Hayling graph format. Python and Parquet/DuckDB remain candidate stack pending measurements.
## Definition of done
Automated fixtures pass, actual race coverage documented, dashboard links to test outputs, and every finding traces to original observations. No private tracks in public documentation. Actual source inventory and implementation remain open.
