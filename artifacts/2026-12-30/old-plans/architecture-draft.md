# Architecture specification — revision 2

Owner authorized incremental prototype development; candidate architecture remains subject to empirical validation. 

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
Acceptance: one race with manually reviewed examples of gate, tacks, gybes, composite rounding, gaps and leg losses; verify cohort against results, trace every metric, quantify uncertainty and reconcile progress accounting. Then expand to regatta. Data inventory, external research, exact race rules and empirical validation remain open. Incremental implementation authorized; validation remains open.

## Normative product requirements — competitive research integration
Sources: competitive-review.md, competitive-evidence-2.md, final-analysis.md. Vendor claims are not independent performance measurements.
| ID | Requirement | Acceptance |
|---|---|---|
| R01 | Linked track, chart, event and evidence selection | Selecting a tack updates all views to the same time/event |
| R02 | Official overall top 15, race cohort, and selectable comparison boat | Preserve published membership even when tracks are missing; show coverage |
| R03 | Comparable-progress gaps in seconds, metres and boat lengths; VMC to mark distinct from wind-relative VMG | Reconcile segment and leg gaps; state boat length and projection assumptions |
| R04 | Wind source, confidence, spatial/time support and manual correction | Conflicting observations yield uncertainty; no fabricated true wind speed |
| R05 | Maneuver entry, execution, recovery and rounding overlays | Trace each phase to original fixes and compare matched baselines |
| R06 | Moving rabbit gate, separate from fixed-line start | Verify candidate against track geometry and event rules; flag ambiguity |
| R07 | Ranked coaching evidence and debrief questions | Each finding links to metrics, alternatives and confidence; no inferred intent |
| R08 | Same-day upload-to-debrief workflow | Measure elapsed time on one race; no target claimed until baseline measured |
| R09 | Optional richer sensor channels, not required for initial GPS workflow | Missing heading, heel, water speed and wind sensors do not prevent supported ground-track metrics |
| R10 | Reproducible developer dashboard | Expose schema versions, dependency hashes, test results and change-impact tutorial |
Video synchronization is deferred as an optional extension. AI coaching, GPS wind inference and gap analysis are existing market capabilities, not unique differentiators. Moving-gate support in competing products is unknown. Hayling VPP is a source of data and candidate methods only.


## Measured representation evidence — observation phase (T07, 2026-12-23)
See [actual measurement report](../../../plan/validation/storage-observation-benchmark.md). The validated one-race observation data returned exactly equal rows in nested JSON, indexed SQLite and Parquet/PyArrow for source ordinal lookup, supported fleet time-window selection, gaps and endpoint lineage. Indexed SQLite was fastest for the tested workloads and least query-process memory; Parquet/PyArrow most compact. This is a candidate working-store and immutable-archive direction, not a commitment to a dual-store or a measured comparison with DuckDB. No reviewed legs, maneuvers, wind or comparable-progress events were available. Full event/metric queries, DuckDB and hybrid evaluation are outstanding. Maintain one authoritative normalized identity and versioned evidence/derived artifacts; use readable JSON exports rather than assuming the full fleet must be loaded into memory. Revisit on actual event queries and repeatability tests.
