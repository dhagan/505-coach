# 505 Coach — chronological work log
Append entries for every substantive work session, including investigations, decisions, changes, failed attempts, validation evidence and remaining tasks. This is distinct from the handoff (current state) and Git history (code changes). Record actual outcomes, not intended outcomes. Never include credentials or raw private tracks.

## 2026-12-23 — reconstructed initial history
This section is reconstructed from the conversation and known commits; it is not a complete verbatim historical log.

| Work | Outcome / evidence |
|---|---|
| Established independent coaching project | Private dhagan/505-coach; Hayling VPP remains source of data and candidate methods |
| Architecture alternatives | cf8421b: nested JSON, relational, graph and hybrid candidates |
| Developer dashboard | ce88134: initial HTML |
| Competitive investigation | 4a3a30e, a9c36b8: candidate competitor evidence; source verification outstanding |
| Final analysis | b780e0a: product priorities |
| Prototype acceptance | 2e1af1e: validation scenarios |
| Requirements refinement | 4d13a9b: R01–R10; a2ff73f dashboard update |
| Documentation publication | 9ccbf64, 8c00dfd: decisions page and attempted navigation; owner later chose Wiki; Wiki write not available |
| GPS normalization | 3e434fa: implementation; 61a9b82: synthetic tests; execution not verified |
| Consolidation | PR 1 merged successfully at 5a27d41; architecture and ingestion branches subsequently confirmed zero commits ahead of main |
| Agent guidance | ef79cc9: AGENTS.md |
| Handoff refresh | a931660; architecture decision register 6b05370 |
| Source investigation | Located Race 1 USA-9252 compressed KML; UTF-8 fetch failed, base64 fetch succeeded, blob 88cd4ed83deaef067f8d6284ded4b1b2928dc23a; decompression not verified |
| KML feature | prototype/kml-adapter: 3c61fb8 adapter, ce56f0e tests, 45ad99d inspection CLI; not merged or executed |
| Owner workflow decision | Feature branches retained; merge validated work into main |
| Richer handoff | f009d92: product journey, data flow, storage experiment, risks, reproduction and reading map |
| Work logging | Owner requested ongoing detailed file log; this file established |

## Next work
Execute committed tests, inspect real compressed KML, validate hashes/counts and actual timestamp layout, document failures and fixes, then merge validated adapter. Wiki synchronization remains outstanding.

## Entry format
Date/time (with zone if known); objective; actions and files; findings and evidence; decisions and rationale; failed attempts; tests actually executed; branch/commit; next action. Mark unknowns explicitly. Append even when an investigation produces no code changes.

## 2026-12-23 — subsequent work
- 3bd6a42: mandatory logging in AGENTS.md.
- 3ab3faf: plan/tasks.md created with T01–T19.
- 241fce3: concise normative specification; 102316b: explicit overall top-15, race-specific and individual benchmarks.
- 9a55309 and bde6cfd on prototype/kml-adapter: nonadjacent source records now suppress motion metrics; regression test added. Execution remains unverified.
- Owner approved independent parallel workstreams: ingestion T02–T05; specification T01; fleet/results T06; UI design R01. Analytics implementation depends on validated observations. No continuous background execution confirmed.


## 2026-12-23 — immediate development run (HST)
- Owner asked to continue immediately, confirming T02 as next work; kept work on feature branch, no merge to main or publication.
- Read current planning and architecture/acceptance/specification/competitive sources, confirmed main 4b859dd and KML head 85ee7ca. Actions run [51469024652](https://github.com/dhagan/505-coach/actions/runs/51469024652) checkout 85ee7ca ran six tests in 0.002 s, OK; locally 6 in 0.005 s, OK. T02 verified.
- Original compressed KML retrieved through authorized private repository base64 connector; decoded and independently verified Git blob/hash, KML structure and GPS-quality counts. Found duplicated out-of-order block and a single unsupported edge. Actual data summary and reproducible commands in [validation evidence](validation/race1-9252.md). T03 complete for subject boat, not fleet.
- Branch sync attempt: PR #2 main → prototype/kml-adapter opened but merge and close connector calls returned argument binding failure; browser was logged out and could not access private PR. Superseded by new branch `prototype/race1-validation` based on current main 4b859dd. Prior branch preserved unchanged. Earlier KML and CI files copied from verified 85ee7ca; new inspection diagnostics and synthetic tests; raw data kept in ignored private local storage only. PR #2 remains open; do not merge it during this run.
- T04: added duplicate conflict ambiguity and null motion on both neighboring edges, plus reproducible inspection and fixture-only regression cases. Code checkpoint bc680c3, local 9 tests in 0.003s, OK; Actions run [51479326980](https://github.com/dhagan/505-coach/actions/runs/51479326980) verified checkout and 9 tests in 0.005s, OK. Full JSON inspect produced and parsed; T05 merge pending. Actual one-track validation is not event or race validation.
- Re-reviewed public vendor docs Njord (wind inference limitations) and SailViewer (progress definition and approximate mark comparison); clarified R03/R04 verification criteria. No superiority claim, external private-data transmission, Pages publication, main merge or Wiki sync.
- Next: T06 fleet inventory and official standings/coverage; unresolved race cohort size, T01 spec completeness, T05 review/merge gate and subsequent T07–T19 remain open. No unattended process claimed beyond the separately scheduled task.


## 2026-12-23 — T06 fleet inventory and standings
- Read active branch c78abe9 and task/handoff checkpoint before changes; retrieved original manifest and all 91 KML.gz blobs from pinned legacy dd70f52 via private connector. Independently validated every compressed Git blob SHA-1, uncompressed SHA-256, manifest count, race/document and sail folder. 88 nonempty, three empty; 159,308 raw points, 155,842 accepted, 3,466 rejected, 210 unsupported edges. No raw data committed.
- Located organizer-published Sailwave scoring table (provisional July 11 17:48) from club and class final-wrap-up links. Parsed all 90 rows; 85 numeric R1 finish ranks, four DNF, one DNC. Reconciled 87 exact identities and three reviewed country-code aliases using same sail and both crews. One unmatched tracker-only entry excluded from ranked cohorts. Numeric discarded score preserved as race finish; no silent replacement or numeric-sail-only identity joins.
- Results/aliases under data/reference, verified per-track inventory and provisional comparison membership CSVs under plan/validation. Full reproduction and provenance in [race1-fleet.md](validation/race1-fleet.md). Added coach/fleet_inventory.py, coach/cohorts.py, nine synthetic unit regressions. Code checkpoint d0a7b6d; [Actions 51486856320](https://github.com/dhagan/505-coach/actions/runs/51486856320) logs checkout exact SHA and 18 tests in 0.015s, OK; local 18 in 0.012s, OK. Main unchanged.
- Overall top 15 includes missing GER 9260; 14 comparison candidates. Provisional R1 top-15 membership includes subject USA 9252 (R1 rank 15 overall rank 21); 14 candidate peers after self exclusion. Requested owner choice of race-specific cohort size (10/15/20); no assumption of approval. T06 inventory and reconciliation verified, final cohort-size decision pending, scoring-table provisional label retained, event-specific support not validated. Next independent T07 storage experiment.


## 2026-12-23 — T07 observation storage measurements (partial)
- T06 race-size decision requested and outstanding; started independent representation benchmark on identical verified source observations. Implemented coach/storage_benchmark.py and two synthetic parity tests, optional PyArrow pin and CI install step. Benchmark data stays in ignored private dir.
- Real observations: 91 track registrations, 155,842 fixes, 155,754 edges. Compared nested JSON, indexed SQLite, Parquet/PyArrow. Checked exact row equality across backends for ordinal lookup, supported common-clock fleet window, explicit gaps and source endpoint trace, repeated with reversed backend order. No event/leg labels used. Initial RSS via getrusage inherited parent high-water; fixed by sampling child process Linux /proc memory; only corrected memory reported. Actual second run sizes 45.931 MB JSON, 36.467 MB SQLite, 6.828 MB Parquet; warm fleet window ~164.9/28.2/33.1 ms and peak query RSS ~186.7/17.8/185.9 MiB respectively. See [measurement report](validation/storage-observation-benchmark.md). DuckDB unavailable and unmeasured; results support further consideration of indexed serving plus compact archival representation, not a final choice.
- Code checkpoint 54d02b6 local 20 tests in 1.040s, OK; Actions 51488036097 installed PyArrow 25.0.1 and both parity tests passed, 20 total in 0.159s, OK. No raw normalized data, coordinates, private query parameters, deployment, or main merge. T07 remains partial pending reviewed event/leg/metric queries and full hybrid; next T08 synchronized track/speed replay can proceed independently of final cohort size.


## T06 configurable benchmark checkpoint — 2026-12-23 (HST)
Owner delegated default selection and requested configurability. `config/analysis-defaults.json` sets independent overall and race cohort sizes to 15 each, USA 9252 as initial subject, and optional individual reference unset. CLI overrides permit changing both sizes, subject and individual reference; resolved configuration and source hashes are retained. Real Race 1 validation reproduced 14 eligible peers for each default cohort, and an independent 20/10 override with GER 9251 reference produced 19/10 candidates. [Aggregate evidence](validation/cohort-config-validation.json) preserves config provenance and source status; the host-published scoring table is still explicitly provisional. Code checkpoint d011355: 24/24 local tests passed. T06 complete; T07 partial; T08 synchronized replay next. T01 consolidation and T05 review/merge remain open. No raw tracks committed, main unchanged, no deployment.


## T08 replay checkpoint — 2026-12-23 (HST)
Implemented the private GPS-only replay generator and linked time cursor, track, speed chart, interval selection, source evidence and configurable playback/boat selection. Integrity-verified real input: three default selected boats, 5,362 fixes, 5,356 supported edges, three gaps; JavaScript model checked every exact fix and edge midpoint. 29 Python tests including Node wrapper and four JS subtests passed locally. Browser executable missing locally; added synthetic [browser workflow](https://github.com/dhagan/505-coach/actions/runs/51494887782), result pending. Code/workflow checkpoint 1227f74. See [T08 evidence](validation/replay.md); no raw coordinates or HTML committed. T08 browser validation remains open; downstream course/event linkage still to come. Main unchanged, no deployment.


**CI verification:** [regression run 51494887638](https://github.com/dhagan/505-coach/actions/runs/51494887638) checked out exact `1227f74702ce31a3896dbfd09623d68b8f244671`; 29 tests in 1.922 s, OK, including the Node wrapper. [Browser run 51494887782](https://github.com/dhagan/505-coach/actions/runs/51494887782), same SHA, passed synthetic Chromium interactive controls and mobile-width checks with zero page errors. Real-data JS model and synthetic browser checks are separate; no local real-data browser run was completed. T08 GPS replay vertical slice complete; reviewed-event linkage is downstream. T09 next. T07 remains partial; no main merge or deployment.


## T09 observed moving-guard and ten-race regression — 2026-12-24 (HST)
Owner clarified the moving viewer PIN track represents the guard boat and race opening occurs at the passage of the leeward limit point. The viewer Start item has the stationary Committee Vessel endpoint; it is a strong provisional tracked limit reference, not official mark-role certification. Same continuous supported geometry processed all ten races: nine valid dates yield unique passages with 0.66–7.44 m separation; Race 6 has signal outside tracking interval and a separate track-only recovery on July 8 14:23:02 UTC with 3.70 m separation. Race 1 geometric opening 12:12:02 UTC, 57.84 s earlier than viewer signal; AUS 9278 unique guard-match candidate (61 samples, median 7.26 m); Race 1 full fleet 83 unique candidate crossings, two multiple, five no candidate (three empty), one pathfinder candidate excluded. USA 9252 candidate 40.17 s after geometric opening. No legal/official assignment, stern offset, closure or scoring claim. 42 local tests passed; code checkpoint 0b07d53; evidence 72c1c6c. [T09 methods and evidence](validation/gate-regression.md), [ten-race regression](validation/gate-ten-race-regression.json), [Race 1 crossing evidence](validation/race1-gate-validation.json). T09 remains partial for official/reviewed start and all-race fleet validation; T10 can use candidate geometry. Main unchanged, no raw tracks committed/deployment.


**CI verification:** [GitHub Actions 51588507824](https://github.com/dhagan/505-coach/actions/runs/51588507824) checked out exact `72c1c6cbcbea6ee64b286d4f8d6f50c8b8383a9f`; all 42 tests in 0.989 s, OK. The ten-race real-data mark-opening regression was separately run privately; CI used synthetic fixtures, not raw fleet inputs. T09 official/reviewed role and start verification plus wider fleet crossing regression remain open.
