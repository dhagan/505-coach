# Architecture review — draft 1

Decision requested: approve a logical architecture and a one-race evaluation, not implementation. 

## Options
| Model | Readability | Fleet queries | Lineage | Tradeoff |
|---|---|---|---|---|
| Existing nested JSON | Excellent for one boat | Requires traversal/flattening | Strong | Repeated observations and tightly coupled derived fields |
| Relational events + Parquet | SQL views and readable exports | Natural joins and windows | Stable source IDs | Requires explicit schemas |
| Graph database | Good relationship traversal | Extra work for numerical windows | Explicit edges | Operational complexity without demonstrated need |
| Hybrid (candidate) | JSON manifests and event exports | DuckDB over Parquet | IDs and versioned manifests | Must prevent divergent copies |

Existing graph reference: https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/docs/graph-schema.md . Preserve source ordinals, uncertainty, composite rounding controls, nonoverlapping supported edges and null reasons. Do not assume existing start or maneuver estimates are validated.

## Logical flow
Raw tracks + official results → normalized fixes and cohorts → course/gate inference → event and wind inference → polar and performance metrics → coaching evidence → report.
Wind and event inference may iterate; record iteration and avoid hidden circular dependencies.
Web UI consumes versioned results, not internal producer objects.

## Candidate contracts
- fixes: race_id, boat_id, source_id, ordinal, utc, lat_deg, lon_deg, quality; edges retain both fix IDs.
- events: event_id, race_id, boat_id, leg_id, type, start/end UTC (nullable), evidence ranges, method/version, confidence, status, null_reason. Composite controls are ordered child records.
- event links: from_id, to_id, relation (precedes, contains, supports); explicit IDs, no database graph required.
- wind: estimate_id, UTC interval, spatial support, direction_from_deg, speed_kn (nullable), uncertainty, method, input IDs; distinguish measured station context and inferred fleet direction. GPS alone cannot uniquely identify true wind speed, heading or current.
- benchmarks: cohort_id, source results URL/version, scope (regatta/race), sail numbers, rank, track availability. Overall top 15 fixed from published standings; race-specific cohort from published race results, propose 15 pending review. No substitution without recording it.
- metrics: event_id or segment_id, metric, value, unit, cohort_id, support, uncertainty, method/version.
- evidence: finding_id, metric IDs, comparison, confidence, alternative explanations, debrief question.
- run manifest: input hashes, schema versions, code revision, config, upstream artifact hashes, tests and output paths.

## Analytical design
Seed rabbit from prior official results and event rule; verify track geometry and crossing, flag disagreements. First-race assignment separately sourced. Estimate wind shifts from coherent fleet course changes with current/leeway and maneuver exclusions; report unknown when unidentifiable. Build one empirical ground-speed polar with angle/condition bins and sample counts, robust quantiles and held-out evaluation; do not label true-wind speed without evidence. Compare speed and pointing jointly, using projected progress. For maneuvers and roundings compare entry, execution and recovery against matched leading boats in similar conditions; integrate progress deficit against a declared counterfactual and avoid double counting. Tactical findings are questions, not inferred intent.

## Evaluation queries
1. Find all upwind tacks for one boat, join evidence to original fixes, compare entry/recovery with both cohorts.
2. Compare race 1 leg 4 progress against benchmarks and partition losses without overlapping windows.
3. Find wind estimate supporting a likely header; return uncertainty and alternate explanations.
4. Resolve moving gate crossing and compare start performance; reject unsupported crossings.
5. Regenerate a report from manifest and compare deterministic outputs.

Prototype nested JSON and relational/hybrid on identical inputs; measure elapsed time, memory, artifact size, query complexity, traceability and correctness. No performance results yet. Python + DuckDB + Parquet is a candidate; Polars/SciPy for computation where justified; Xarray only if a supported gridded wind model emerges. Plotly candidate for interactive plots.

## Build and review
Stages: ingest → normalize → cohort → course/start → events/wind → metrics → evidence → report. Version contracts, use dependency hashes to invalidate downstream artifacts, expose stage status and tests. Candidate CI: GitHub Actions, unit tests for geometry and boundaries, schema validation, golden fixtures, integration and reproducibility tests. Tutorial: change recovery threshold, run affected stage, inspect diff, rerun dependent metrics/report, review tests. No tests executed yet.
Acceptance: one race with manually reviewed examples of gate, tacks, gybes, composite rounding, gaps and leg losses; verify cohort against results, trace every metric, quantify uncertainty and reconcile progress accounting. Then expand to regatta. Data inventory, external research, exact race rules and empirical validation remain open. No implementation approved.
