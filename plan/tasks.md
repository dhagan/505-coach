# Engineering tasks
Canonical actionable backlog. Architecture: architecture-draft.md. History: work-log.md. Handoff: handoff.md. Check off only with evidence.

## P0 — current
- [ ] T01 Expand architecture draft into consolidated factual specification; preserve R01–R10; add schemas, algorithms, evidence, diagrams, quantitative acceptance and traceability.
- [x] T02 Execute existing ingestion and KML regression tests; [6 original and 9 current tests passed in GitHub Actions](validation/race1-9252.md).
- [x] T03 Decode original Race 1 USA-9252 KML gzip; verified timestamp structure, hashes, counts and gaps in [validation evidence](validation/race1-9252.md).
- [x] T04 Inspect invalid/duplicate/reversed timestamps and adjacency; conflicting duplicate motion suppressed; synthetic and one-track validation completed in [evidence](validation/race1-9252.md).
- [ ] T05 Readable inspection output generated and validated; review/merge of successor branch prototype/race1-validation remains pending (no main merge authorized during this run).
- [x] T06 [Full fleet inventory and host-published results reconciliation verified](validation/race1-fleet.md); independent overall/race cohort sizes default to 15, configurable subject and optional individual reference; [config validation](validation/cohort-config-validation.json). Scoring source remains provisional; event support is a downstream gate.

## P1 — one-race vertical slice
- [ ] T07 [Observation-level nested JSON, indexed SQLite, and Parquet/PyArrow benchmark measured with exact parity](validation/storage-observation-benchmark.md); reviewed event/metric query comparisons and DuckDB/hybrid evaluation remain pending.
- [x] T08 [Synchronized track and speed replay implemented; real-data model and synthetic browser CI verified](validation/replay.md) (R01,R09); reviewed-event linkage downstream.
- [ ] T09 [Tracked guard/limit geometry verified in ten-race opening regression; Race 1 fleet crossing candidates implemented](validation/gate-regression.md) (R06). Official SI, nomination, closure and reviewed crossings pending; Race 6 source signal conflict explicitly recovered as candidate.
- [ ] T10 Infer and manually review legs, tacks, gybes and roundings (R05); emit human-readable, versioned event graph with supporting source ordinals.
- [ ] T11 Integrate environmental context and evaluate fleet wind inference and uncertainty (R04/R09); use current predictions as explicitly uncertain context, not GPS-derived truth.
- [ ] T12 Build empirical polar and benchmark cohorts (R02).
- [ ] T13 Compute comparable-progress gaps and nonoverlapping loss windows; test 9252 Race 1 leg 4 hypothesis (R03).
- [ ] T14 Generate ranked evidence and debrief questions (R07).
- [ ] T15 Measure upload-to-debrief elapsed time (R08).
- [ ] T16 Developer dashboard, dependency tracking, reproducibility tutorial (R10).
- [ ] T20 Sailor results workspace: linked race/leg/boat/cohort, gap, event, gate, wind/current, polar, results and debrief views (R01–R09); see acceptance breakdown below.

## Documentation and delivery
- [ ] T17 Verify competitor source claims.
- [ ] T18 Sync private Wiki when supported; no public visibility changes.
- [ ] T19 Review one-race acceptance before expanding to regatta.

## Completed implementation (not validation)
- [x] Architecture draft R01–R10 and prototype acceptance plan committed.
- [x] Initial normalization and synthetic tests merged.
- [x] KML adapter, tests and inspection CLI committed on prototype/kml-adapter.
- [x] Chronological work log and expanded handoff created.
- [x] Canonical task backlog created.

Each task update must include evidence or blocker in work-log.md. Use feature branches and validated merges. Verified code checkpoint 54d02b6 on prototype/race1-validation: 20 tests passed in Actions, including both storage parity tests. All 91 manifest inputs verified; T06 configurable-cohort checkpoint d011355 passed 24 local tests; analytical acceptance remains open. T08 replay implemented; 29 local and Actions regression tests passed; synthetic Chromium workflow passed (1227f74). T09 geometry regression implemented; 42 local and GitHub Actions tests passed; official start review remains open. Next T10 candidate event geometry; T07 remains partial.


## Audit follow-up — 2026-12-24 (canonical work breakdown)

Retain T01–T19 and R01–R10; T20 explicitly tracks the sailor-facing UI that was not separately scoped. Parent checkboxes are not acceptance of the entire product. Status: open, in progress, blocked, implemented, verified, or accepted. Only check an item once its stated acceptance is evidenced, and keep requirement-level acceptance separate. A dependency can start on explicit versioned interfaces/fixtures; do not fabricate outputs for blocked upstream stages.

| Subtask | Priority | Depends on | Exit evidence |
|---|---|---|---|
| T01a Requirements traceability | P0 | Existing audit | Every R01–R10 and new environment/UI acceptance item maps to task, test and artifact; reconcile race cohort default and numerical tolerances |
| T10a Leg boundaries and event graph — IMPLEMENTED; owner review pending ([evidence](validation/race1-legs.md)) | P0 | T06, provisional T09 | Race 1 reviewed legs and leg/event evidence JSON, explicit unresolved boundaries |
| T10b Maneuver and rounding phases | P0 | T10a | Manually reviewed tacks, gybes, composite roundings, phase boundaries, unit tests and source IDs |
| T11a Inventory measured/forecast environmental sources — SOURCES VERIFIED; metadata review pending ([evidence](validation/environment-source-inventory.md)) | P0 | None (can proceed independently of T10) | 35 weather CSVs and manifest verified; locate and hash previously downloaded current data; document source, station/model, temporal and spatial coverage, units, direction convention, time zone, quality and gaps; report missing sources rather than assume coverage |
| T11b Environmental adapters — NORMALIZATION VERIFIED; alignment pending ([evidence](validation/environment-source-inventory.md)) | P0 | T11a | Normalize available measured wind and modeled/predicted tidal-current vectors into distinct UTC, georeferenced versioned artifacts; test conventions, alignment, coverage and missing inputs |
| T11c Fleet-derived wind graph | P1 | T10a, T11a | Compare defensible inferred directions/shifts against context where supported; store uncertainty, alternatives, support, manual corrections; abstain where unsupported |
| T11d Current sensitivity | P1 | T11b, T10a | Compare ground-based and model-current-adjusted estimates with uncertainty; document assumptions and avoid claiming measured current/through-water speed; GPS-only outputs remain valid when current is unavailable |
| T12a Empirical polar | P1 | T10, T11 | One supported polar with sample counts, condition bins, quantiles and holdout evaluation; explicit unlabeled/unknown wind-speed bins, not invented true-wind speed |
| T13a Gap and attribution | P1 | T10, T12; T11 for wind/current-dependent quantities | Time/metres/boat lengths at comparable progress, intra-leg hotspots, leg reconciliation and residual, distinct VMC/VMG; separate observable loss from uncertain attribution. Verify Race 1 leg 4 hypothesis without assuming answer |
| T14a Evidence-ranked debrief | P1 | T13 | Ranked observations, evidence IDs, alternative explanations, confidence and crew questions |
| T16a Actual developer dashboard | P0 scaffold; P1 integration | T01a; each stage manifest | Per-stage status, inputs/outputs/hashes, schema/config/revision, tests, timings, dependencies and private evidence links, generated from real run metadata; no static success claims |
| T16b Executable developer tutorial | P1 | T16a, T10b, T13 | Change threshold; show dependency invalidation, regenerate, diff, CI/tests and resulting evidence; runnable example, not prose-only |
| T20a Results UI scaffold | P0 | T01a, T08 | Private navigation and shared selection; use fixture/explicit unavailable states until analytical outputs are ready |
| T20b Core sailor views | P1 | T10–T13, T20a | Race/boat/reference selector, standings and splits, synchronized track/time/event/evidence, cumulative and intra-leg gap plots in seconds/metres/boat lengths, maneuver and rounding comparisons, gate, wind/current provenance and polar; browser interactions and missing-state tests |
| T20c Ranked results/debrief UI | P1 | T14, T20b | Click each hotspot/finding to drill into the exact interval, metric, uncertainty and underlying evidence; results not inferred sailor intent |
| T15a End-to-end timing | P1 | T14, T20 | Measure actual private upload-to-debrief on Race 1, record hardware, inputs, timing and failures |
| T17a Competitor capability matrix | P1 | T01a; T20 for controlled review | Map Njord, SailViewer, SAP, Outsail, SailSix capabilities to tests/evidence; where practical compare same input. Mark vendor claims, untested gaps and explicitly deferred video/sensor features separately |
| T19a Release acceptance | P1 | All required first-slice gates | Audit R01–R10 with working UIs and test evidence; fail incomplete requirements; separately review ten-race gate opening vs full-fleet starts and regatta expansion; approve merge only after validation |

### Execution and reporting policy

- Keep this backlog stable. Update task scope, priority, dependencies, acceptance criteria or meaningful status/blocker milestones only; record individual execution runs and numerical test results in the work log and linked validation evidence, not here.

- Immediate order: T10a/T10b events; independently start T11a/T11b source inventory/adapters, T16a and T20a scaffolding. Then connect T11c/d → T12 → T13 → T14 → T20b/c → T15 → T19 (T17 comparison alongside). T05 review/merge and T07 final storage experiment remain separate gates; T09 official review remains open. Parallel execution is an option only for independently authorized work, not a claim that background workers are running.
- Store implementation status and verification evidence with each task: dependencies, output contract, branch/commit, exact unit/regression/browser and real-data result, artifact path, blocker, next action. Use `plan/work-log.md` chronologically for decisions and failed attempts, `plan/handoff.md` for the resume checkpoint, and eventual T16a dashboard for an automatically generated view of the same status.
- Do not mark T11, T16, T20, or R01–R10 accepted from plans alone. Keep unsupported environmental channels explicit and optional for GPS-only metrics. Do not publish private tracks or change main without the agreed validation/merge gate.
