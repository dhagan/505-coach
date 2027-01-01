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


## 2026-12-24 — original design / UI acceptance audit (HST)
- Owner asked to verify original design criteria, developer dashboard, tutorial and results UI against researched products. Reviewed normative specification R01–R10, architecture, prototype acceptance, task backlog, competitive-review/evidence/final-analysis, actual replay source and gate evidence. At audit start feature branch compared 102 commits ahead of main `4b859dd`, 0 behind. Main still has the initial architecture/ingestion slice; do not equate branch work with a merged release.
- Reused existing private validation workspace. All 28 available changed coach/, tests/, config/ and replay-workflow files matched remote Git blob hashes; local copy lacked tests.yml (remote CI workflow exists). Local `python -m unittest discover -s tests -v`: 42 tests, 1.969 s, OK. Separate `node --test tests/test_replay_model.js`: 4/4. Confirmed remote push CI run 51588507824 concluded success for 72c1c6c. Attempted real-data browser check using system Chromium, but launcher points to missing binary; no fresh real-data browser pass. Existing synthetic Chromium CI pass remains the browser evidence. Reran same ten-race opening regression on private course windows: nine supported passages; R6 metadata date conflict retained with a separate geometry recovery candidate. Neither official adjudication nor all-race full-fleet crossings validated.
- Acceptance matrix (strict delivery criteria, not implementation count): R01 PARTIAL — synchronized replay speed/map/evidence and shared cursor verified; no reviewed event UI. R02 PARTIAL — configurable independent cohorts and identity/missing retention verified; host results provisional; no matched leg/metric comparisons or full cohort UI. R03 OPEN — no intra-leg or leg time/distance/boat-length deltas, VMC/VMG/reconciliation, or race 1 leg 4 answer. R04 OPEN — wind graph/inference/correction UI absent. R05 OPEN — reviewed legs, tacks, gybes, roundings and loss phase comparisons absent. R06 PARTIAL — moving gate geometry and opening regression; official SI/pathfinder/closure and reviewed crossings unresolved; no gate analysis UI. R07 OPEN — ranked hotspots and evidence-backed debrief questions absent. R08 OPEN — no full upload-to-debrief workflow or timing. R09 VERIFIED for supported GPS-only ground track/speed slice, not full future analytical product. R10 PARTIAL — static design dashboard and five-step tutorial text exist; no generated run/dependency/schema/hash/test dashboard or executable change-impact walkthrough.
- Research traceability: Njord and SailViewer linked track/graphs partially satisfied; their maneuver alignment/recovery, polar and performance overlays still open. SAP/regatta rankings partly satisfied through source reconciliation; wind provenance and fleet analytics open. Outsail leader/selected-boat, leg and gap/maneuver views open. SailSix GPS wind shifts, laylines and VMC open. Actual vendor-to-Coach controlled comparisons still pending T17/T19; video and richer sensor inputs remain explicitly not required in slice one. No uniqueness/parity/superiority claim.
- UI acceptance recommendation: (1) generated engineering dashboard with actual per-stage status/config/schema/dependency hashes/CI and private evidence links; (2) executable developer tutorial with a parameter change, invalidate/regenerate, diff and test walkthrough; (3) sailor workspace with race/boat/reference selection, results table/leg splits, linked race course/track/speed, progress-gap chart in sec/m/boat lengths and intra-leg hotspots, event comparison and gate/wind/polar views, ranked debrief and source evidence. Keep private tracks private; no publication. Original discussion mentioned top ten per race; current branch default is 15 for each independently configurable cohort; retain configurability and explicitly reconcile the user's intended default rather than silently changing it.
- Additional blockers: T01 consolidated traceability/schema/algorithms, T05 review/merge, T07 event/DuckDB-hybrid experiment, T09 official and full-fleet crossing reviews, T10–T16 analytical workflow and dashboard, T17/T19 comparative and acceptance tests remain open. No functional code changed, no merge, no deployment. Next: T10 reviewed leg/events and build dashboard/results acceptance scaffolding against these requirements without fabricating analytical values.

## 2026-12-24 — updated task management (HST)
- Owner asked how the newly identified tasks will be managed, including previously unintegrated wind and tidal current data. Extended the single canonical backlog in `plan/tasks.md` at 201b1d0: retain existing task IDs and requirements, add T20 for sailor UI, break down T11 environmental inventory/adapters, fleet wind graph and model-current sensitivity; add T16 actual dashboard/tutorial and concrete acceptance/dependency/evidence gates. T10 legs/events, T11a environment source inventory, T16a dashboard and T20a UI scaffold are immediate independently startable pieces; no new worker execution claimed. Source availability and quality must be verified before ingestion. Distinguish measured/inferred/predicted environmental vectors, missing support and uncertainty. No code changes or tests in this planning-only update; no merge or publication. Existing 42-test and ten-race regression evidence unchanged. Next: T10a candidate leg/event graph and T11a source inventory, plus UI/dashboard scaffolding when authorized.

## 2026-12-24 — resumed T10/T11a source inventory (HST)
- Owner resumed implementation; leave specification structure unchanged. Retrieved pinned Race 1 full course JSON and matched Git blob 7a5b48a3126236da836046b7e14336fbe5d653b4. Viewer course order and 10 positioned items available for T10; no leg/rounding validation performed yet.
- T11a: verified 35 Solentmet station-day CSV Git blobs and original download SHA-256 via CRLF reconstruction; 9,683 rows, 9,669 numeric valid wind triples, 14 direction-unavailable; all manifest row counts match. Evidence committed at cd67cf2 in [environment-source-inventory.md](validation/environment-source-inventory.md). Chimet offshore beacon, contextual rather than onboard wind. No modeled wind field claimed.
- Owner confirmed previously downloaded current data from another site, previously authenticated; candidate provider Copernicus Marine, but not confirmed. Searches of accessible repository code/commit references, saved files and workspace did not yield the actual original current file. Await exact path/location; no repeat download or credential request. T11a partial, T11b station adapter and T10 geometry independently proceed. No raw tracks, environmental files or credentials committed; no code/tests changed during inventory.

## 2026-12-24 — T11 recovered current data and adapter milestone (HST)
- Owner confirmed data was saved previously; broader branch search located legacy analyze-race-v2-fleet-viewer. At owner request, Hayling VPP PR #3 opened, reviewed and merged (045bb1ce), nine commits and 318 files. GitHub reported no conflicts; the same legacy stale course-control test failed on both old main and feature; owner explicitly approved merge despite it. Verified branch is now contained in main and current JSON blob unchanged. No 505 Coach merge occurred.
- Confirmed all five saved current files by exact Git blob SHA-1 and SHA-256. Copernicus AMM15 17,472 unique model samples; Open-Meteo 4,608. Raw Open-Meteo normalized conversion checked; raw NetCDF hash verified, array decoding not yet independently checked. No repeat download or token. Provider metadata for four wind stations verified, Emsmet coordinates flagged for independent confirmation rather than guessing. Explicit inherited BST offset remains review item.
- Independent T11b modules environment.py and environment_batch.py plus pinned manifest and fixtures committed in c4c97ba, 972cc94, 40ec41e, 6f60d5d. Private run normalized 35 station-day CSVs and two model datasets; 37 generated artifacts, 9,669 supported station vectors and 22,080 model vectors, repeated byte-identically. Local 51 tests in 1.646s OK; [CI run 51597099467](https://github.com/dhagan/505-coach/actions/runs/51597099467) 51 in 0.520s OK. See [T11 evidence](validation/environment-source-inventory.md). No raw inputs or credentials committed. No on-course current correction or fleet wind inference claimed. T11a recovery milestone and T11b normalization milestone recorded once; unresolved metadata/temporal and spatial alignment remain.
- Owner asked not to change tasks.md every time a run executes. Keep it as stable canonical priorities/dependencies/task acceptance; update only meaningful changes or milestones/blockers. Work-log records each run, detailed test evidence stays in validation files. Next T10a leg/event graph using source-verified course metadata; T11c/d downstream. Main unchanged; no deployment.


## 2026-12-24 - T10a leg boundaries and event graph
- Branch `feature/t10a-leg-event-graph` from `prototype/race1-validation` 324f90f. Baseline 51 tests, OK (1 skipped, PyArrow absent locally).
- Added `coach/legs.py`, `coach/split_check.py`, `config/legs-defaults.json`, `tests/test_legs.py`. Final local suite: 70 tests, OK (1 skipped). CI not run for this branch at time of writing.
- Race 1: 492 boundary times compared with viewer splits, median difference within 3 s at every control, two over 10 s. Two runs byte-identical. [Evidence](validation/race1-legs.md).
- Failed attempt: the first version missed three gate roundings that never reached the line, and labelled a retired boat's line crossing as a finish. Fixed with a labelled close-approach basis and the `isolated` status. A first isolated rule also wrongly caught GER 9281, whose Mark 4 passage falls in a data gap.
- The local Hayling checkout converts line endings, so its course.json fails the pinned hash; original bytes were read from Git instead. The check was not relaxed.
- Next: owner review of USA 9252 boundaries; T10b maneuver phases.

## 2026-12-24 - T10a accepted
- Owner instructed that T10a be marked done. Code checkpoint cd021de, pushed on `feature/t10a-leg-event-graph`. No individual boundary review notes were supplied; this is acceptance, not a new validation result. Parent T10 stays open for T10b.
- Next: T10b maneuver phases; T01a, T16a and T20a can proceed independently.

## 2026-12-24 - Local viewer
- Owner asked for one way to see the pages, dashboard and evidence. Added `coach/viewer.py`, `view.cmd` and `tests/test_viewer.py` on `feature/t10a-leg-event-graph`: a read-only, this-computer-only home page that finds the newest generated pages in this checkout and its worktrees, and renders the Markdown evidence.
- Fixed `coach/replay.py` reading its web files without UTF-8, which garbled text on Windows. Its known slider defect (one microsecond per arrow key) is not fixed.
- Local suite: 75 tests, OK (1 skipped, PyArrow absent). Checked in a browser: home page, 21 documents, dashboard and its 23 links, results and replay with real data, no console errors.
- T01a, T16a and T20a are finished on their own branches and not merged. Tutorial (T16b) is not built.

## 2026-12-24 - Parallel work merged and backlog gaps filled
- Owner instructed merging everything, including into main. Merged without conflicts: T01a (6150b8d), T10b (fd7c3f3), T16a (cdcd746), T20a (a4da751). Combined local suite before later edits: 115 tests, OK (1 skipped, PyArrow absent).
- T01a: no requirement R01-R10 is verified as a whole; R01, R02, R06, R09 partial, the rest open. Event graph assembly still has no unit test, and hashes depend on line endings.
- T10b: 741 tacks, 204 gybes, 319 roundings; USA 9252 has 12 tacks, 4 gybes, 4 roundings. Side-switch check missed 1 of 766 on beats and 11 of 244 on runs. No manual review, so it stays open.
- T16a: runner and dashboard; status derived from hashes. Added the T10b stage at merge. The environment stage has not run on this machine (inputs absent).
- T20a: results page with one shared selection; five views marked unavailable.
- Owner found that basic measures such as port and starboard time were missing. Reread SailViewer and Njord help pages and added T21-T34; see [gap review](../artifacts/2026-12-30/old-plans/analysis-gap-review.md). Owner prioritised headers and lifts (T27) and overstanding (T28).
- Owner defined overstanding output (count and duration, short ones unimportant) and asked for a "top of the cone" analysis (T34). Assumption to confirm: "last 300-400 m" means the approach to each windward mark. The threshold for a short overstand is not set.
- Known replay defect remains: its slider moves one microsecond per arrow key.
- Next: T21, then T22 and T28.

## 2026-12-24 - T35 new analyses specified
- Owner asked why the new analyses were only in the task list. Added R11 (R11.1-R11.14) to the specification, each mapped to T21-T34, and noted them as open in the traceability matrix. Documentation only.
- Owner input still needed: the short-overstand threshold, the top-of-cone distance, and confirmation that it applies to each windward mark.
- main was fast-forwarded to 8f6e44f before this change, after CI passed on that commit.

## 2026-12-24 - T36 GitHub build and page checks
- Owner asked for an automated GitHub build, and for AGENTS.md to cover workflow upkeep and keeping AGENTS.md, the specification and tasks aligned, with permission asked first.
- Added `tests/pages_browser_check.py` and `.github/workflows/pages.yml`: builds the home, results, replay and dashboard pages from made-up data and checks them in Chromium. Private race analysis stays local.
- The first local run failed on a missing page icon (404) on the home page, the second on the dashboard; both pages, and the replay page, now declare an empty icon. All three workflows then passed on GitHub for c8996de, so T36 is done.

## 2026-12-24 - T21 and first T27: tacks, headers, wind arrows
- Owner asked for visual feedback per tack ("we think you were on a header for this amount"), wind arrows on the track, a view of the planned pages, and a look at SAP's repository.
- Added `coach/tacks.py`, its configuration and tests, a pipeline stage, the Tacks and headers page, and wind arrows on Track and speed. [Evidence](validation/race1-tacks.md).
- Exploration first: on leg 4 both tacks swung left together; on leg 1 they did not; on the runs they moved apart. Headers are therefore claimed on leg 4 only.
- Failed attempt: the first agreement test passed leg 1 at 0.54 because of which windows it sampled. It now keeps the weakest result (0.19), so leg 1 is unknown.
- SAP source read, not run. Ideas not yet in the plan are listed in [results-pages.md](../artifacts/2026-12-30/old-plans/results-pages.md) and await the owner's choice; no tasks were added for them.
- Next: owner review of leg 4 headers, then T22 and T28.

## 2026-12-24 - Coaching questions, speed per tack, overstanding, top of the beat, turn cost
- Built in the T10b session on `claude/t10b-maneuver-phases-22bed6`; the owner approved the merge there. main fast-forwarded to 02c7a75. Local suite: 164 tests, OK (1 skipped, PyArrow absent). Browser check on made-up data: 32 pages at 1280 and 390 px, no page errors.
- T22 [speed per tack](validation/race1-straightline.md): upwind, USA 9252 matched the race top 15 and neither tack was clearly weaker. Downwind on port it sailed faster but higher, losing about 74 m, on 3 tacks only.
- T28 [laylines](validation/race1-laylines.md): no clear overstand for USA 9252; one tack too close to call. The 10 s threshold is a placeholder.
- T34 [top of the beat](validation/race1-topcone.md): leg 4, last 300 m took 2:08 against a typical 1:27 for the race top 15, with 2 tacks against none.
- T23 [turn cost](validation/race1-turncost.md): USA 9252's tacks cost about the same as the top boats'. One leg 5 gybe cost about 48 m.
- Added [25 coaching questions](../artifacts/2026-12-30/old-plans/coaching-questions.md) as the results front page, and a maneuver review page. The page plan in that document is still a proposal.
- None of these results has been reviewed by hand. tasks.md and specification.md are unchanged and await the owner's permission.
- Next: T26 start and T29 side of the beat, in the T10b session, on a branch.

## 2026-12-24 - T26 and T29 merged; T25 places gained and lost
- Owner said "Merge it, keep going". main fast-forwarded to 50ac69e: T26 [gate start](validation/race1-start.md) and T29 [side of the beat](validation/race1-courseside.md), built in the T10b session. Checked first: 175 tests, OK (1 skipped, PyArrow absent); browser check 34 pages, no page errors.
- Added T25 on `feature/t25-places`: `coach/places.py`, its configuration and tests, a pipeline stage, and a place chart and table on the Legs page. Question 3 now has an answer. [Evidence](validation/race1-places.md).
- USA 9252: 8th at Mark 1, 6th at Mark 1A, 10th at Gate 3, 13th at Change 2, 15th at Mark 4 and the finish. Finish order matched the viewer for all 81 boats. Mark 1A and Mark 4 often differ from the viewer by a place, cause not found.
- Correction: the 41 s loss at the top of leg 4 (T34) is mostly where boats came in, not how they sailed. Measured straight upwind, USA 9252 was 9th fastest of 81 over the last tenth. The T34 evidence and the page now say so. The places on leg 4 went in its first fifth.
- Failed attempts: a first evidence draft gave 7th at Mark 1 and said nothing changed near the top of leg 4 without mentioning that T34 disagreed; checking against the output caught both.
- tasks.md and specification.md statuses are unchanged and await the owner's permission.
- Next: question 11, whether the boat tacked on shifts sooner or later than the top boats.

## 2026-12-24 - T25 and T27 shifts merged, question 11 partly answered
- Owner said "Merge both": T25 places (`6f3a8e8`) and the T10b session's T27 shifts work (`7b3334b`).
- Connected `coach/shifts.py` to the pipeline and the results page. Question 11 now has a partial answer. It never says sooner or later, because this race has too few headers tacked off to compare. [Evidence](validation/race1-shifts.md).
- Race 1 on real tracks: 17 stages succeeded, wind and tide skipped (input files missing). The shifts output matches the T10b session's (`fd169f6ea5b5...`). For USA 9252 the page answers 6 questions, partly answers 14, and 5 are not ready.
- Failed attempt: the first page check read an old results page, because the builder does not overwrite an existing file. Rebuilt under a new name and rechecked.
- Observed: configuration hashes differ between checkouts when Git gives the file different line endings. The places results themselves were identical.
- The early leg 4 finding (about 5 degrees lower at the same speed) is in the evidence only, not on the page. Cause unknown. No result has been reviewed by hand.
- tasks.md and specification.md statuses are unchanged and await the owner's permission.
- Next: owner recollection of the first minutes after Gate 3; T24 cost split; other races for shifts and gate timing.

## 2026-12-24 - "Start on everything": T24 time split, wind station check, four parallel sessions
- Owner said "start on everything" after a list that included updating the task list. Statuses for T11c, T13a, T16a, T22-T29 and T34 updated in tasks.md. specification.md unchanged.
- Started four sessions on separate files: any race with one command, speed and mark roundings (questions 18, 24), downwind choices (questions 20, 21), and the T16b tutorial. None is merged.
- T24: added `coach/timesplit.py`. USA 9252 against the other race top 15 boats: sailing further was a clear cost on legs 3, 4 and 5 (about 18, 60 and 28 s); turns were a clear smaller cost on the same legs; speed was not a clear cost on any leg. [Evidence](validation/race1-timesplit.md).
- Extra distance was checked a second way. Legs 1, 3 and 5 agree. Leg 4 falls from 225 to 137 m with coarser sampling; the likely reason, corner cutting at extra tacks, is untested.
- T11b: collected the 37 pinned wind and tide files from the owner's hayling-vpp repository. All fingerprints matched, and the environment stage ran here for the first time.
- T11c, first check: added `coach/windcheck.py`. Only 1 of 5 wind stations turned the same way as the fleet's leg 4 estimate, so the leg 4 headers and drift are marked doubtful on the page and in the evidence. [Evidence](validation/race1-windcheck.md).
- SAP ideas checked against the code: 2 of 10 built, 4 partly, 4 not built. See [results-pages.md](../artifacts/2026-12-30/old-plans/results-pages.md).
- Failed attempts: the first distance cross-check stopped on a GPS gap; the first page answer listed gains before a cost, caught by a test; a bracket error in the page script, also caught by a test.
- Checks: 199 tests, OK (1 skipped, PyArrow absent); browser check 38 pages at two widths, no page errors.
- Next: merge the four sessions' work once reviewed; then T14 debrief.

## 2026-12-24 - T15a: any race with one command (built on branch claude/any-race-e9d8dc)
- Added `coach/race.py`, `race.cmd`, `coach/races.py` and `config/races.json`. The command takes a track folder and course file, runs every stage, says what is missing and builds the page in `.private/races/`. The viewer's home page lists the races built. Code commit `e491c3f`, followed by a small warning and this evidence. [Evidence](validation/all-races.md).
- Verified: Race 1's 17 stage outputs and results page are byte-identical before and after. Full suite 202 tests, OK (1 skipped, PyArrow absent), test files run in parallel. Nine of ten races build a page; pages checked in the app's browser at 390 px for three boats each, no errors. `pages_browser_check.py` was not run (no Playwright here).
- Race 6 gives only a replay: its course file has the wrong start date, which was not repaired. Races 7 to 10 have nothing on tacks, laylines, sides or shifts, because upwind and downwind could not be told apart by speed.
- Timing for Race 1, files to page: 97 s on the owner's laptop. A race-day trial without any standings took 108 s.
- Without a published result, the race group is the first 15 to finish by GPS, and the page title says so. It matched the viewer's top 15 in 6 of the 8 races where it is used.
- Found, not fixed: a few boats have mark times wrong by up to 79 minutes that are still labelled as ordinary candidates (USA 9262 at Race 10's Gate 3, for example). The command warns about it.
- Hypothesis: USA 9252 led the gate open in Race 4, because its track matches the guard boat's. It has no start or leg 1 there.
- Failed attempts: rewriting `manifest.csv` changed every recorded fingerprint, so it is now copied as it is. Counting every boat that crossed the finish let a retired boat into Race 3's top 15. The start analysis crashed on a small made-up fleet and now says "unknown".
- Every stage of an earlier Race 1 pipeline folder now shows as out of date, because the code changed.
- Next, for the owner: whether Race 6 may use the start time found from the gate boat, and adding published scores for races 2 to 10. For development: wrong mark times, and telling upwind from downwind when speeds are similar.

## 2026-12-24 - All five pieces merged
- Owner said "Merge all five": the T24 time split and wind check, T31 held speed and mark roundings, downwind choices, the T16b tutorial and T15a any race. Conflicts in `coach/results.py` and this log were resolved by hand.
- Connected to the pipeline and results page: held speed (question 18), gybes and side of the runs (20), gate mark (21) and mark roundings (24). All four are partly answered. Question 25 is the only one with no answer. The tutorial is on the viewer's home page.
- Race 1: Gate 3 cost USA 9252 about 14 s against 11 s for the middle of the race top 15, nearly all after the mark. Evidence: [roundings](validation/race1-roundings.md), [gate mark](validation/race1-gatechoice.md), [runs](validation/race1-gybes.md), [held speed](validation/race1-heldspeed.md).
- The wind station check is left out of `coach/race.py` because its files cover one event, so headers on pages built that way carry no station check.
- Failed attempt: an earlier conflict check silently did not run, because this Git is too old for `merge-tree --write-tree`. The owner was told and it was redone.
- Checks: 260 tests, OK (1 skipped, PyArrow absent); browser check 45 pages at two widths, no page errors.
- Next: wrong mark times in races 2 to 10; telling upwind from downwind in races 7 to 10; then T14 and T33, which question 25 needs.

## 2026-12-24 - Wrong mark times fixed (branch fix/mark-times)
- Owner said "Fix the mark times". Three faults in `coach/legs.py` were fixed: passes in the first seconds of a race, retired boats given the second lap's marks, and two marks close together. Method and evidence: [race1-legs.md](validation/race1-legs.md), [all-races.md](validation/all-races.md).
- Correction: the owner had been told that our mark times were wrong by up to 79 minutes. The largest gaps look like the viewer's mistakes. Our times for those boats run in order and sit close to the fleet's middle. Our own mistakes were in races 1, 3, 4, 5, 8, 9 and 10, mostly for boats that retired or had no start.
- No time for USA 9252 changed in any race. In Race 1 only two retired boats changed, GBR 9236 and USA 9179.
- Not settled: GBR 8383 in Race 2, and GBR 7144, SWE 9181 and BEL 9121 in Race 3.
- Checks: 263 tests, OK (1 skipped, PyArrow absent); browser check 45 pages at two widths, no page errors.
- Next: tell upwind from downwind in races 7 to 10; then compare races for question 25.

## 2026-12-24 - Upwind and downwind in light wind (branch feature/light-wind-legs)
- Owner said "Merge it" for the mark-time fix, which is now in `main`, then "keep going".
- Races 7 to 10 had no tack or layline analysis because the fleet sailed at much the same speed both ways. Where speed cannot decide, `coach/maneuvers.py` now takes leg 1 as upwind, as it is after a gate start, and records that in `label_basis`. The build command says so too.
- Checked against recorded wind: Bramblemet and Chimet are within 19 deg of straight upwind on every leg taken as a beat in races 7 to 10. No label changed in races 1 to 5. Evidence: [all-races.md](validation/all-races.md).
- A turn cost at or below zero now reads "nothing we could see" instead of a negative number.
- Not checked: whether thresholds set on Race 1 suit light wind.
- Next: compare races for question 25, what to practise (T14a, T33).

## 2026-12-24 - Comparing races (branch feature/habits, on top of feature/light-wind-legs)
- Owner said "keep working". Added `coach/habits.py` and an "Across your races" page, and question 25 is now partly answered. Method, results and limits: [across-races.md](validation/across-races.md).
- Nine races: no cost in seconds repeats. USA 9252 sailed lower on the beats and higher on the runs than the overall top 15 in 8 of 9 races.
- Mistake caught before it was shown: the run angle was first labelled as deeper when it means higher.
- Checks: 272 tests, OK (1 skipped, PyArrow absent); browser check 46 pages at two widths, no page errors.
- Next: owner review of the pattern on the runs; check light-wind settings; crew questions for T14a.

## 2026-12-24 - Race comparison and light-wind work merged into main
- Owner said "Merge both". `main` was fast-forwarded from `51386dd` to `1dc53d8`, which holds `feature/light-wind-legs` and `feature/habits`.
- The main Race 1 page was rebuilt with the race comparison and installed. For Race 1, 6 of the 25 questions are answered and 19 partly answered.
- The viewer was restarted from `main`. Every link on its home page opened, including "Across your races".
- Checks: 272 tests, OK (1 skipped, PyArrow absent); all three GitHub workflows passed on `main`.
- Deferred by the owner ("Not now"): checking whether layline and turn-cost settings chosen on Race 1 suit light wind. Until then, treat those answers for races 7 to 10 with caution.

## 2026-12-25 - Debrief requirements started (branch debrief-interview/claude, first on docs/debrief-requirements)
- Owner asked for a `requirements.md` for the debrief. First draft: [requirements.md](requirements.md), one entry per question, all marked not agreed. The "must tell us" and "why" text and DB26 to DB31 are proposals.
- `v1-25-questions` tags `main` at `f5f5fe4`.
- Owner asked to delete `prototype/kml-adapter`. It was removed from GitHub at `a7e9d4d` after a verified full bundle was saved in the main checkout's `.private/backups/`.
- Its notes were compared with `main` after deletion. Two specification sections were never carried over: R09 input channel precedence, and R05 maneuver observability (keep detected turns that cannot be scored, with the reason). Adding them to the specification needs the owner's agreement.
- `AGENTS.md`, `plan/specification.md` and `plan/tasks.md` are unchanged.
- Next: go through the requirements with the owner, one question at a time.
- Owner set the tenet, now at the top of the requirements: how many mistakes, where, and how to correct them, not who sailed the perfect race. The debrief opens with the mistakes. A Race 1 example was drafted from existing evidence; the definition of a mistake and the advice wording are proposals.
- Owner added a bucket for the best track on the course against ours, with where the winners went, headers and lifts, and gating early or late. Requirements now have eight buckets and DB32 to DB35. How far to take "best possible route" is open, because the specification rules out an unsupported wind map.
- Owner asked for a deep search for other wind sources, recorded as T37 in tasks and R04.2 in the specification. Findings: [wind-source-search.md](validation/wind-source-search.md). Best measured addition is Thorney Island; best model is AROME HD, 1.5 kn and 10 deg off Chimet on average over nine race hours. Neither can time a shift within a leg. Nothing was added to the analysis.
- The interview branch is `debrief-interview/claude`.
- Interview: five plain buckets replace the eight. The owner set the content of bucket 1, How did we do. The debrief uses no AI. Correction: the three places lost on leg 4 went before the first tack, so they are no longer tied to extra tacks. Buckets 2 to 5 are open; requirements, specification and tasks get a full matching update when the interview ends.
- Interview: bucket 2, What did the leaders do, has six questions in the owner's preferred wording. A rewrite of them was rejected. Who counts as a leader is open.
- Interview: the owner added "Which gate did they take?" to bucket 2 and turned down questions on headers, overstanding and places at the marks there.
- Interview: bucket 2 gained the second-beat question. Bucket 3 is conditions only, with four questions; lifts or headers moved to bucket 1.
- Interview: the mistakes moved from bucket 1 to bucket 4. Bucket 1 is how it went, bucket 4 is what went wrong, the cost and the fix.
- Interview: bucket 4 renamed "Where were our mistakes?" and set in race order, agreed by the owner. Lifts and headers sit there. The five buckets now open the requirements, with the earlier draft below. Bucket 5 is proposed only.
- Interview: bookkeeping notes taken out of the five buckets at the owner's request; open points moved below the line.
- Interview: "buckets" are now called "parts" in the requirements.
- Interview: the tenet is now "What worked? What did not work? And how do we fix it?" The earlier wording, all about mistakes, was too negative. Open: only Part 5 asks what went well.
- Interview: a second line under the tenet says the debrief is not interactive with AI and is derived by code.
- Interview: every question shows the answer first, then how it was determined.
- Interview: each answer also shows a short percentage for how sure we are. No percentages exist yet; they need results checked by hand.
- Interview: answers are shown as a table: question, answer, how we know, how sure.
- Interview: the owner rejected "not tested yet" as a value. The example now shows a percentage, marked as layout only; a question with no score leaves the box empty.
- Interview: the parts are now "sections", labelled S1 to S5.
- Interview: maneuvers added to S1.
- Interview: sections are lettered R, L, C, M and H instead of S1 to S5, and each question is numbered under its letter. Risk noted: R1 to R9 look like the specification IDs R01 to R11.
- Interview: sections keep S1 to S5 with the letter beside them; questions keep the letter and number.
- Interview: sections read "S1 R: Result. How did we do?" and so on. The owner dropped "Where did they sail compared with us?" from S2 because it overlaps with which side they went; the two after it moved up to L6 and L7.
- Interview: S4 is now E for Errors, with questions E1 to E17.
- Interview: "mistakes" is now "errors" throughout the five sections.
- Interview: the owner preferred "mistakes" after all, so the questions say "mistakes" again. S4 is still lettered E for Errors.
- The owner ended the requirements stage. Wrote the three documents: [requirements.md](requirements.md) is the owner's page only, T38 to T46 are the work. At the owner's request the specification was rewritten to hold only what applies to the debrief, covering all 42 questions; the previous one is kept whole in [specification-archive.md](../artifacts/2026-12-30/old-plans/specification-archive.md). The first draft moved to [debrief-interview-notes.md](../artifacts/2026-12-30/old-plans/debrief-interview-notes.md).
- R07, which asked the software to generate questions, is replaced by R12: answers from fixed rules and no AI.
- Proposed, not chosen by the owner: leaders are the first three finishers; the good, OK and bad rule; the test for a mistake. No code was written.
- Specification rules now run 1 to 15. They were R12.1 to R12.9, then the kept rules R01, R02, R04, R06, R08 and R09 as 10 to 15. Older notes that say R12 mean rules 1 to 9.
- Specification rules trimmed to one short line each at the owner's request. The fuller wording is in commit history and the archive.
- Owner asked for the specification to be grouped into rules, decisions and how each question is worked out, with the last one locked. The lock is a written instruction, not a technical block. The event graph, data, storage and sailing rules moved from AGENTS.md into Decisions; AGENTS.md now covers how to work and points to the requirements, specification and tasks. Its out-of-date "work directly on main" line was dropped, since the later branch rule replaced it. The single polar stays under "Set aside for now", and testing JSON against other storage stays in T07.
- Owner asked for the other relevant items to go under the rules: seven moved from Decisions to become rules 16 to 22. Decisions keeps only the choices. The locked section was not changed.
- Owner took the "Rules" heading off the specification. The 22 numbered lines now sit straight under the title.
- Owner: line 1 of the specification now says deterministic, and the two JSON event graph lines moved from Decisions into the numbered list as 14 and 15, so the later lines moved down two.
- Owner asked for the specification to be cleaned up, keeping no AI, the JSON event graph and the boat park wording. Overlapping lines were merged, 24 down to 19, grouped as debrief, comparing, then tracks. Dropped as detail: the list behind "traces back" (point numbers, UTC times, units, confidence, method version), which the event graph and the archive still carry.
- Going through the specification line by line with the owner. Line 1: "same words" replaced by the words coming from templates.
- Line 1 kept. Line 2 now points to the summary table in the requirements instead of repeating it.
- Line 2 also names the four table headings.
- Old line 3 is gone: "can't call it" goes in the How sure column, so it joined that line. 18 lines now.
- Owner: "can't call it" is not helpful. It is now "not enough data", plus what is missing. Two notes inside the locked table (C2 and C3) still have the old words until the owner says to change them.
- Owner: How sure has four levels, High, Medium, Low and Not enough data, instead of a percentage. What sets each level is not decided yet (T42).
- Line 4 is just "Boat park wording". The owner approving the advice list stays in T41. The table heading "Question" felt odd to the owner, who then said it was fine, so it stays.
- Line 5, click an answer to see it on the track, is a maybe. T45 no longer requires it.
- Line 5: the owner leans toward hotspots on the track rather than clicking an answer. Still a maybe; "where we gained or lost" is Claude's reading of it.
- Owner removed the good, OK and bad line. 17 lines now. How the debrief words a good or bad result is undecided, for T38.
- Line 6 agreed: compare with the race top 15; the leaders are the first three home.
- Correction from the owner: the leaders are not the first three home. They are the top 15 in each race and the top 15 in the final results. The matching line in Decisions was folded in.
- Owner added line 18: leave out inverted races, where five or more of the leaders finished more than ten places below their average. Taken here as the overall top 15 and their average over the nine Hayling races, by GPS places. One-off check: Race 9 is inverted (5 of the 13 with a finish). Race 2 is next with 4 of 14; every other race has 1 or 2. Boats without a GPS finish were not counted, and one more in Race 2 would tip it. Not built yet; added to T44.
- Owner removed line 7, the test for what counts as a mistake. S4 simply answers its own list of questions. Inverted races is now line 17.
- Owner confirmed: an inverted race still gets a debrief, but is not counted in the final mistakes across races (S5).
- Line 7 is now: in general, state gains and losses in boat lengths, not time. "Never count the same loss twice" left the specification but stays in T41. The locked table still says seconds in E16 and H2.
- Line 8 is now "These are gate starts." The moving-gate detail, including checking the gate boat, stays in the archive (R06) and in the start code.

## 2026-12-25 — Chat context recovery

- Recovered the existing local workspace at snapshot `496a650` (remote snapshot `2f1858e2`), local branch `master`, with prior uncommitted debrief, conditions, targets, test and planning changes intact. No configured Git remote in this checkout; no push or merge attempted.
- Rebuilt the Race 1 debrief in memory using existing private artifacts: 46 rows, 30 provisional Low-confidence answers and 16 Not enough data. The saved debrief JSON is older (16 answers); no generated files overwritten during recovery.
- Ran `python -m unittest discover -s tests -v`: 280 tests, all OK, 53.898 s. This does not establish real-data acceptance or target-card parity.
- Next step: resume the debrief implementation from the existing working tree; regenerate the report, resolve missing evidence/rules, verify polar support and review with the owner. No implementation changes in this recovery session.

## 2026-12-25 (HST) — ChatGPT debrief task planning
- Owner requested tasking before implementation and reinstated S6 polars/targets with parity or better than the legacy PDF. Started from Claude interview commit `2f1858e2`; prior ChatGPT history is preserved on `backup/chatgpt-before-claude-sync-2026-12-25`.
- Added S6 requirements/specification; kept original locked question measurement table byte-identical. Examined legacy Hayling VPP target card, polar notes, handoff and fit code; exact target PDF not located. Preserved older tasks in the archive; canonical backlog has 46 individual question tickets and 20 shared engineering/acceptance tickets, all open, with per-ticket acceptance cases and execution order.
- Planning checks: exact 46 unique question ticket IDs match the specification; 20 shared tickets; locked table identical. `git diff --check` passed. Prior baseline local unit suite: 272 tests passed in 43.850 s. No new implementation is included in the planning checkpoint; draft local implementation is not counted as done. Next: T38.01–04 and first ready question tickets; run full suite on implementation checkpoint. No main/Claude changes.

## 2026-12-25 (HST) — first debrief code checkpoint
- Commit parent: planning checkpoint `aff1e63ce57ef006cc7357eea74064700afa57f5`. Implemented first deterministic registry/report, existing race pipeline integration, provisional conditions and within-boat/race connected-bin target fitting, plus focused tests. Preserved older task-ID lookup for legacy UI via task archive.
- Private Race 1 pipeline: 91 original track files, approx. 2m20s; optional split checking absent because source CSV unavailable. Separately generated Chimet conditions/windcheck and empirical targets using normalized private environmental input. Race/overall target samples 546/559; three/four provisional references; no independent race holdout possible with one input race. Current correction, actual PDF parity, per-race/event target presentation, matched time/leg comparison and held-out boat validation still open.
- Regenerated report JSON and HTML twice, byte-identical; 46 distinct rows (30 Low, 16 Not enough data); 932 JSON artifact pointers resolved. Missing C2–C4, E2/E4/E6/E11/E14/E15/E16/E17 and H1–H5. Not every provisional answer fulfills its locked measurement definition; no row-level owner review or confidence threshold approval. A repeat write to existing paths was deliberately rejected by private output guard; used new filenames.
- Full local `python -m unittest discover -s tests -v`: 280 tests, 40.899s, OK. Earlier draft run failed legacy task lookup during edits; corrected to search canonical and archived tasks. Final focused legacy results tests: 16, 0.995s, OK. No CI/browser verification in this checkpoint; `git diff --check` clean. Next: T38.02 point trace and T38.03 cohort checks, question-specific test cases, remaining error/conditions/habits, polar card and actual PDF. No raw tracks committed, no main/Claude changes.

## 2026-12-25 (HST) — Claude build branch, polar reference note
- Owner asked for a durable note on the Hayling VPP polars in its own folder. Added [plan/polars](polars/README.md) with the owner's comments, how the targets were made, known limits, and copies of the tide-corrected v1.1 cards. Derived figures only.
- Owner's direction: the tide-corrected cards are the reference and the way the wind was found is to be kept. The simpler one-wind-per-leg targets built earlier today are being replaced.
- Owner decided there is no tide correction in the debrief, because it would make implementations hard to compare. The tide-corrected target card stays a separate printable card. The proposed test of tide-corrected answers is dropped.

## 2026-12-25 (HST) - Debrief build, branch debrief-build/claude
- Owner asked to merge the Claude interview branch into `main` (fast-forward to `2f1858e`, 272 tests OK), then to pick up where ChatGPT left off with background agents.
- Built in parallel and merged here: R, L, C, E, H and P sections, the E16 cost ledger, inverted races, evidence tracing, leader groups, the debrief page, wind and tide in the race build, the light-wind gybe fix, and the targets.
- Found and fixed: wind, targets and habits never reached the debrief in a normal build; overstanding was charged for more than was sailed past the line (Race 9, 161 m for about 60 m); two parts of the code counted tacks differently (Race 1 first beat, 3 against 5).
- Owner decisions: gains and losses in boat lengths; lineage is needed; the Hayling targets and their wind are the reference; no tide correction in the debrief.
- Corrected along the way: "lower on the beats and higher on the runs in 8 of 9 races" no longer counts as a habit once inverted Race 9 is left out. Overstanding is not the costliest mistake in Race 9, because the leaders overstood about as much.
- Real tracks were processed in the owner's cloud session at his direction. Nothing private was committed.
- Checks: 503 tests, OK, 1 skipped. Race 1 lineage passes. All nine buildable races built, and later the same evening all nine passed the lineage check.

## 2026-12-25 (HST), night - Decisions with the owner
- Owner approved: E16 and H2 in boat lengths; the out-of-date wording fixed; targets from the top 15; a VMG section before the polars.
- Owner's rule for limits: in boat lengths, answered by how the regatta's top three sailed. Late start is 2 lengths behind the PIN. Overstanding is a loss of 6 lengths; it was first built as distance past the line and he corrected it. A light-wind gybe counts after 10 lengths each side. The rest are measured: [top-three-limits.md](validation/top-three-limits.md).
- He first chose 20 lengths sooner than the leaders for an early tack, then asked for the top three to set the limits, which gave 195 lengths from the start. Shown both, he kept his own.
- Fixed: a fresh copy of the project could not make the wind and tide files, because `.private` did not exist. Found by following the rebuild guide from a clean clone.
- Drafted [advice lines](../artifacts/2026-12-30/old-plans/advice.md), then approved by the owner and built in (E17).
- Owner asked for everything to be merged to `main`.
- Repeat build: all nine races built again from a clean clone and raw tracks, on the rules before these decisions. Every answer and input hash matched, and all nine passed the lineage check.
- Owner approved the rule for how sure, the V1 to V3 wording, the Race 6 start from the gate boat, a fleet estimate for which side had more wind if it holds up, and hotspots.
- Rolled is redefined by him: in a boat's wind shadow or back wind, and having to tack away. Off the start: we were rolled in Races 2, 7 and 8, and rolled one boat, in Race 5. He then said it is only useful at the start, so there is no downwind version.
- He wants a moment named by leg, percentage and metres to the mark.
- Merged everything to `main` at `73e95c3`, including the ChatGPT backup branch's history. GitHub's page check then failed because it expected six sections; fixed.
- Weather station files were committed to the build branch by mistake (`99ca9da`) and removed in the next commit. No tracks were involved.
- A race build now reads the raw tracks once. Race 6 builds for the first time, on the start from the gate boat: 47 of 49 answered, lineage passes.
- Tested whether the fleet's relative speeds can say which side had more wind. They cannot: port and starboard tack disagree. [Evidence](validation/wind-by-side.md). C3 stays unanswered.
- Hotspots built: `tracks.html` in every race build shows the leaders' tracks over ours with the three biggest gains and losses on each beat and run.
- All ten races built twice on the final rules; all ten pass the lineage check. Dated folder refreshed.
- Polars checked again on the final rules, see [reproduction](polars/reproduction.md). Hotspots no longer count the first tenth of leg 1: in a gate start it showed false gains, 56 BL in Race 10. The target card's old "Top 10" heading is corrected.

## 2026-12-27 (Tokyo) - Short report, run script and review
- Owner asked for a simpler report, which side was favored by leg, a requirements note, an sh-only run script with settings, a runbook, a rule in AGENTS.md, and a review of what is being built.
- Built `coach/summary.py` (prototype), `run.sh`, `config/run.conf`, `RUNBOOK.md` and `artifacts/2026-12-27/`. AGENTS.md has the new rule.
- Pathfinder in Race 4 checked again at his request: the published list names USA 9252, and its track stays a median 6 m from the gate boat. He does not remember it. Kept, unless he says otherwise.
- Verified: `run.sh` ran weather, build and check on Race 10, and the report on all ten. Two reports from the same builds are identical. A full ten-race run through the script has not been done, nor a run on Windows.
- Checks: 535 tests, OK, 1 skipped.
- Open: top ten against top 15, and late at 2 against 3 lengths. The full debrief is unchanged.
- Owner asked for the regatta summary at the end of the PDF, and for the PDF in the dated folder. Both done.
- Owner asked for a report for Mike Holt (USA 9266). Added `-b` to `run.sh` and `--boat` to `coach/summary.py`. A full rebuild of Races 1 and 2 for his boat gave the same report as using the races already built, so nothing needs rebuilding for another boat.
- Races without a clear mark time now say so on the map page instead of stopping the report (USA 9266, Race 9, second beat).
- Owner approved adding wind, gate, VMG, turn counts, mistakes with fixes, and habits to the short report, and taking out two repeated items. Built, for any boat. `habits.compare` now works for any boat without writing files; for ours it gives the same result as before.
- Owner: the tool will run every night after racing. Added `run.sh -N`, which builds only new races.
- Owner asked about faster languages. Advice given: stay in Python, build races side by side first, then Go for the slowest stages if needed. Nothing changed.
- Owner wants reports for himself and Mike Holt only, not the whole American team.
- Checks: 539 tests, OK, 1 skipped. A real nightly run with Race 10 taken out built it again and gave the same report.

## 2026-12-27 (Tokyo) - American team
- Owner asked to merge to `main`: done at `b6f9d05`, which had passed both GitHub checks.
- Owner asked for the short report for every American boat. Made for the other seven; the PDFs are in `artifacts/2026-12-27/US team/`.
- Four boats stopped the report because of races they did not sail through. Those races now get one short page. Tests added.

## 2026-12-27 (Tokyo), afternoon - Refining the short report's requirements
- `main` moved to `3599f83` at the owner's request. Tag `v2-short-report` was refused by GitHub from this workspace (403); the owner was given the steps.
- Second round of requirements settled and written as N19 to N27 in `artifacts/2026-12-27/REQUIREMENTS.md`. No code changed.
- Built `config/coach.conf` and `coach/settings.py`: 34 readable settings, copied by `run.sh` into the technical files. Only the late start changed, from 2 to 3 BL, at the owner's request; specification and advice line updated to match.
- Rebuilt all ten races with it. Every race passes the lineage check. In the short report for USA 9252, only the late-start advice wording changed.
- Fixed: `run.sh check` failed the second time, because it would not replace its own earlier result.
- Found: building races side by side left Race 9 out of step with the habits file until it was built again. Do not build side by side until that is handled.
- Requirements N30 to N32 added: shift costs with an asterisk, the dashboard as a run map, and one event graph with an index.
- Checks: 544 tests, OK, 1 skipped.

## 2026-12-27 (Tokyo) - Graph design
- Owner asked for a deep think on the graph: flexible, durable, accurate, fast, and open to new questions. Interviewed him, read outside sources, and tested a throwaway chain and index on all ten races. Design and results in `artifacts/2026-12-27/GRAPH.md`.
- Pieces can add up exactly to the leg. Sideways distance times shift explains part of who gained on beats with a trusted shift; not proven on the rest. The first piece of Beat 1 is not solved.
- Requirements N33 to N36 added. No product code changed.

## 2026-12-27 (Tokyo) - Chain, gains and phone tracks
- Built `coach/chain.py`, `coach/gains.py` and `coach/trackview.py`, with tests. Pieces add up to the leg and legs match the short report closely. The gate boat stands in for leaders who had not started, which fixes the first piece of Beat 1.
- Corrected: runs were already measured looking downwind. The report's wording was unclear and is fixed.
- Owner pointed out that boats ahead pull away. Tested and supported on beats, not on runs. Compared with the ten boats nearest us, most of our downwind loss goes away. See N42.
- Checks: 550 tests, OK, 1 skipped, before the phone PDF was added; the affected tests run again after it.

## 2026-12-27 (Tokyo) - Research: judging a race from tracks alone
- Owner asked to add the coach's order and its numbers to the research, if they make sense. Checked first; added as section 14 of `research.md`, with a phone PDF in `artifacts/2026-12-27/`.
- Left out: a published claim that first-beat progress matters ten times more than any other skill. The article's own numbers do not support it.
- Softened: bad air is about 0.7 BL a minute, not 1.1, once crowding is allowed for; extra tacks are a question, not a fault.
- New, answering the owner's question: windward mark approaches cost 66 BL over 18 beats in the last 20 BL, nearly all in six approaches in Races 7 to 10.
- Corrected: Chimet is on a beacon about a mile out to sea, not on shore. Fixed in the report wording, the review and the polar notes. The PDFs already made and the saved polar card data still have the old words.
- These numbers come from test scripts outside `run.sh`. Section 14.7 ideas are not approved and not built.
- Checks: 13 tests that cover the report and the run script, OK. The full suite was not run.

## 2026-12-27 (Tokyo) - Everything on the list built
- Owner said "Do it all", asked whether 16,000 lines is the least, and asked for readable methods. He had said no to the ideas in section 14.7 of the research, so those were left out, except comparing with the boats near us, which he had asked for himself.
- Removed unused code: the storage speed test, the hand check of tacks and the one-time gate check, with their tests. `storage_benchmark.py` is now `observations.py`.
- New: `index.py` (one record a race, `pieces.json`), `shiftcost.py`, `winners.py`, `questions.py` with `config/questions.conf`, `fetch.py`, `runmap.py`. The short report, tracks and new pages all read the one record.
- Short report: turns instead of percentages, "deeper" downwind, gate marks by side, gap to the winner and to 10th, mistakes against the race's top ten, port and starboard gains, boats near you beside the top ten, shift costs with an asterisk, saved questions, how to read it.
- Shift costs: the check is stricter now and still passes only Race 2 Beat 2, Race 3 Beat 2 and Race 7 Beat 1.
- Run: all ten races, two passes, 32 minutes; all ten pass the check back to GPS points; reports 68 seconds. USA 9266 and USA 8867 reports also made. 559 tests, OK.
- Not proven: the download was tested only with made-up scripts, because TracTrac can't be reached from this workspace. Wind for a new day is still added by hand.
- The PDFs for the other eight American boats in `artifacts/2026-12-27/` are the older version.

## 2026-12-28 (Tokyo) - Race 1 review with the owner, first round
- Owner wanted it ultra clear that mark losses compare how we rounded with how the fastest boats rounded. Added a mark roundings table to each race: our cost, the top ten's at the same mark, and the difference. Marks that can't be measured say so, which he accepted. 18 of our 41 roundings are measured.
- Owner asked for a tighter debrief without repeats. Each race is now two pages. Of the full debrief, only the top of the beat, the gate and the leaders' best speed and angle are added. The full debrief is still built for reference.
- The full debrief's first line now says the mark gaps are a running total. Open question to him: 127 or 221 BL behind the winner.
- Independent check of the report numbers merged (`ffff94d`): core numbers confirmed, wrong side words in the tracks fixed. Four method questions are open.
- Owner asked for the version he had reviewed, with only the write-up shorter and more accurate. First two pages restored with the diagrams at full size (a two-page version with small diagrams was a mistake). Third page: what went wrong and what didn't, against the race's top ten, then mark roundings, top of the beat, gate and leaders' best.
- How sure: the approved rule had only been applied to some questions; the rest said Low by default. Now applied to R1, R2, E2, E3, E6, E8, E10, E11, E14 and E15. Only High and Medium answers are written out; the rest are one line. No measurement or limit changed. The full debrief picks this up at the next rebuild.

## 2026-12-28 (Tokyo) - Four workers combined
- Owner asked for several workers to drive it to complete. Branches `work/nightly`, `work/regatta`, `work/check` and `work/docs` merged into `debrief-build/claude`.
- Nightly: new wind files are checked and used by themselves, late files cause only their races to be rebuilt, bad races are named and left out, a second run at once is refused. Practice night, Races 9 and 10: 8 min 33 s.
- Regatta: one settings file each, own folders. The made-up regatta now goes through the weather step too.
- Merge fix: the nightly run had lost its second pass; a test caught it.
- All ten Hayling races rebuilt with two passes on the combined code. All pass the check. Race 1's pages match what the owner has word for word. 591 tests, OK.
- Not tested: TracTrac, wind downloads, Windows, a real second regatta.

## 2026-12-28 (Tokyo) - Merged to main, American team reports, three workers
- Owner approved the merge. `main` fast-forwarded to `a54a91d`; both GitHub checks passed.
- French Nationals: owner parked them, tracks not downloaded. Nothing about them is in this repository.
- Remade the short report for the other eight American boats in the three-page shape. In `artifacts/2026-12-28/US team`.
- Started, each on its own branch and copy: missed tacks and gybes (`work/turns`), tracks and report on one speed and angle method (`work/tracks`), a damaged track leaves out one boat and a fuller wind file is accepted (`work/damaged`).

## 2026-12-28 (Tokyo) - Tracks method and damaged tracks combined
- `work/tracks`: tracks and short report share one speed and angle method (`gains.matched`); the old method and its short code are removed. Report text unchanged. Leg totals with and without asterisked pieces measured for the owner: seven USA 9252 legs differ.
- `work/damaged`: a damaged track leaves out one boat and is named on the pages; more than seven stops the race (10 leaders less the 3 needed; owner to confirm). Fuller wind file accepted when earlier readings are unchanged. Tried on a copy of Race 1; normal Race 1 identical.
- Combining the two by hand broke the tracks page's script: 1 page instead of 38, while every test passed. Fixed, and `tests/test_web_pages.py` now reads every page's script.
- 600 tests, OK.

## 2026-12-28 (Tokyo) - Missed tacks and gybes, waiting for the owner
- `work/turns` (`bf124bd`), not merged. Checked against 125 boat-legs judged from the raw positions: misses 40 to 13 of 476, false turns 2 and 2, turns in a row to the same side 98 to 47 across the fleet. Race 3 was not cleanly held out.
- The rule "held one side before and the other after, 10 BL each" now applies on every beat and run, not only in light wind. That is a wider rule, so the owner decides.
- All ten races rebuilt in the worker's copy; evidence checks pass, 598 tests. USA 9252 gains three tacks and one gybe. One leg total moves: Race 9 Run 1, +7.3 to +8.0.

## 2026-12-29 (Tokyo) - Going through the report with the owner
- Owner: the grey lines on the hotspot maps say little; wants the optimal track. Added a blue line: the top ten boat that gained most on that leg, named with what it gained. The other nine are paler. The darker grey for boats also top ten overall is gone from these maps.
- It is a real boat's track, not a calculated perfect one. Maps slightly taller; still 33 pages.
- Owner: "Angle +12" makes no sense. It is boat lengths, not degrees. One joined column proposed; waiting for his answer.
- Owner: the blue line must be for where he was on the course. It is now the best of the ten boats that began the leg closest to him (by time at the mark, or at the gate on the first beat), with what it gained on him. Where he beat all ten, it says so and shows the next best.
- Owner misses the "what we did wrong" answers that were hidden for being Low, and wants them in a table with High, Medium or Low at the end and a line or two on why when it is Low. Page 3 now has all of them. The reason given is the test the answer did not pass. The rule for High, Medium and Low has not changed. Answers that found nothing wrong but are Low stay in one line.
- Seen, not changed: Race 1 calls Gate 3 "wide in" while the rounding table has it 1.4 BL better than the top ten. Put to the owner.

## 2026-12-30 (Tokyo) - The report scrubbed for contradictions, red and green
- Owner asked why a high and slow run was not picked up (Race 2, Run 1). The debrief judges both runs together and Run 2 hid it. Page 3 then said "no sign of a problem". Owner asked for a scrub of the whole report, and red for wrong, green for right.
- All 33 pages read. New `coach/agree.py` holds page 3 and the list of mistakes to the report's own tables. The debrief's questions, limits and rule for High, Medium and Low are unchanged. Changed in the short report:
  - Angle is judged leg by leg and tack by tack, on beats and runs. Too high downwind is now found in 7 races, not 1.
  - Side is judged by what it cost next to the top ten, on beats as well as runs. Races 3 and 10 no longer call Run 2 the wrong side, because our side gained there.
  - A wide or slow rounding is not a mistake if it cost no more than the top ten's (Race 1 Gate 3, Race 7 Mark 4, Race 10 Mark 1).
  - Race 3: the GPS puts us at both gate marks, so that rounding is not judged.
  - One count of the leaders' tacks and gybes everywhere. "About the same" only where it is.
  - Race 7's start is "close but slow", not "good".
  - One line a mistake over the event. Side losses carry an asterisk, as estimates.
- New setting `SMALLEST_LOSS=5` BL: an angle or side that cost less is not called a mistake. Chosen here; the owner has not confirmed it. There is no agreed fix for the wrong side of a beat.
- Every report now checks itself and prints DISAGREES if two pages clash. None for the nine American boats.

## 2026-12-30 (Tokyo) - Edges, never lumped legs
- Owner: "Do not lump legs together. It's the edges that matter." An edge is the stretch between two turns.
- Short report: angle is judged edge by edge, side leg by leg, each overstand on its own, and each has its own How sure. The list of mistakes has a row for each place with its own loss, and no totals. Page 2 lists the other edges in place of the port and starboard totals. The event page shows the worst and best edges and the worst single case of each mistake, in place of the totals for beats and runs. It now has two pages, so the report is 34.
- Still added up, by their own definition: the owner's saved questions (port or starboard on the runs) and the Habits answers.
- Some answers moved: Race 10 "too high" was Medium over both runs together and is Low edge by edge, as each edge has few minutes to compare.

## 2026-12-30 (Tokyo) - Why the leaders went there: pressure, angle or current
- Owner: where the leaders went is a left or right trend for the leg, not an edge. The reason is pressure, angle or current.
- New `coach/pressure.py`: boats compared in the same minute on the same tack. More pressure on a side is named only if boats there were at least 0.2 kn faster for each 100 BL (new setting `PRESSURE`), on both tacks, towards the mark too, and by three times the doubt. Each boat's usual speed on the race's other legs is taken off, and boats near a layline are not used. Stored in `pieces.json` (`race-pieces-3`).
- Found at Hayling: Race 2 Beat 1 (left), Run 1 and Run 2 (right), Race 7 Beat 2 (left), Race 10 Run 1 (right). In all three legs of these where a side clearly paid, it was the side with more pressure. Race 4 Run 2 had more on the left while the leaders went right, so it is not given as a reason.
- Angle is the wind shift and the long tack or gybe, as before. Current is the tide model, on beats only; it is too coarse to tell the sides apart on most legs.
- Tried and left out: whether the wind bends across the course. It showed on most beats, but an even bend helps both sides alike, so it can't say which side was better.

## 2026-12-30 (Tokyo) - Documents reviewed; pressure on runs only
- Went over all 130 .md files with the owner. Two requirements lists, and the newest rules in neither. He wants them merged, and to see the draft before anything is replaced: `artifacts/2026-12-30/REQUIREMENTS-DRAFT.md`.
- Mistake found: pressure was added without checking `validation/wind-by-side.md`, which had shown that the pattern on beats is mostly not wind. Pressure was taken off the beats, and the owner objected: if it can be determined, say so. Tested each leg on its own, tack by tack and in random halves of the fleet: Race 2 Beat 1 and Race 7 Beat 2 hold up and stay. The test is now stricter and the same for beats and runs. Race 4 Run 2 and Race 10 Run 1 no longer pass; Race 7 Run 2 now does.

## 2026-12-30 (Tokyo) - Requirements approved
- The owner went through the merged draft by voice, rule by rule, and asked for it to be signed, dated and kept still. `plan/requirements.md` is now the one list. The specification's three lines that disagreed were brought into line.
- Blue line: he wants an estimate of the optimal leg from where we were, not a real boat. Tried on Race 1 as a mock (not in the report): every boat's speed at each place, minute and tack, brought to the pace of the three fastest of the top ten, and a search for the quickest route. On 24 legs of six races its time is close to the fleet's best. It fails on Race 2 Run 2, where it is slower than we were, and is doubtful where few boats sailed.
- Still to build: the blue line, top ten in the full debrief, VMG and targets, Habits and saved questions by edge, the Trends name, and "angle" kept for the wind only.

## 2026-12-30 (Tokyo) - Documents put away, version 0.9
- The owner asked for the documents to be put in a dated folder, the latest to be used from now on, and for a tag, a commit and a merge. That is the yes for `main`.
- Moved 15 old plans to `artifacts/2026-12-30/old-plans`, with the documents as they were in `before/`. The 25 December snapshot is left as it was.
- `plan/` now holds the requirements, specification, tasks, handoff, work log, research, polar notes and test notes. Tasks starts with the eight that stand before 1.0. AGENTS sends a worker to the requirements first, not to the old drafts.
- Version numbers start here: `v0.9.0`. GitHub refused the tag push (403), so the tag is only in the working copy.

## 2026-12-31 (Tokyo) - Blue line built, target speeds looked at
- The owner saw the first blue line go right on Race 1 Beat 1 when the leaders went left: "the blue line should definitely track what the leaders did somehow". Then: "if you were farther behind the optimal track is not the leaders track". It now follows water two of the top ten sailed, and that pull fades to nothing at 200 seconds behind.
- A boat's pace is judged only against boats close by. Before that, a boat in poor wind all leg was taken for a slow boat, which hid the better side.
- 35 of 40 beats and runs get a line. Four were sailed as fast as the estimate, and Race 4 Beat 1 has no start.
- Targets tried on the top ten in a scratch copy. Next to the top fifteen: upwind within 0.5 degrees and 0.05 kn, downwind within 2.5 degrees and 0.11 kn. Not switched yet. The weak spot is downwind: a race left out is missed by 2.3 to 2.8 kn.
- Made the reports for all nine American boats and GER 9258 with the blue line. They are in `artifacts/2026-12-31`. A row or two spills onto an extra page in USA 8867, 9179 and 9247.
- Saved: status page, email and requirements PDF in `artifacts/2026-12-31`, and the target figures in `plan/validation/targets-top-ten.md`.

## 2027-01-02 (Tokyo) - Merged into main
- The owner said yes to merging `debrief-build/claude` into `main`: the blue line, the new wording and the ten reports.

## 2027-01-02 (Tokyo) - Target logic studied
- The owner said the target logic had been a struggle and asked for a deep look, with GitHub and papers. Findings in `plan/validation/target-logic.md`: two gears downwind, and beat speed foretells a run better than Chimet. Mock sent. No product change.
