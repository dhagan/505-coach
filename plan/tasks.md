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
- [ ] T10 Infer and manually review legs, tacks, gybes and roundings (R05).
- [ ] T11 Evaluate fleet wind inference and uncertainty (R04).
- [ ] T12 Build empirical polar and benchmark cohorts (R02).
- [ ] T13 Compute comparable-progress gaps and nonoverlapping loss windows; test 9252 Race 1 leg 4 hypothesis (R03).
- [ ] T14 Generate ranked evidence and debrief questions (R07).
- [ ] T15 Measure upload-to-debrief elapsed time (R08).
- [ ] T16 Developer dashboard, dependency tracking, reproducibility tutorial (R10).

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
