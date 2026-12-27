# 505 Coach — living handoff
## Owner decisions
Independent coaching application; main branch only; Wiki preferred over Pages; no public deployment requested now. One-race prototype before regatta expansion. Readable generated event graph and auditable evidence are existing requirements.
## Current checkpoint
Architecture and prototype merged into main at 5a27d41d919364517fb0fbad485a1369287471cd. coach/ingest.py normalizes UTC, validates coordinates, sorts, deduplicates, computes spherical ground distance and suppresses speed across gaps. tests/test_ingest.py contains synthetic regression tests; execution of committed suite not independently verified. No real race ingestion or event graph implemented yet.
## Source and contracts
Private dhagan/hayling-vpp contains original compressed KML tracks according to owner; exact paths, bytes, race coverage and KML structure not yet verified. Start with race 1, boat 9252 and fleet. Preserve source hash and ordinal; inventory missing boats, gaps, rejected records. Official overall top 15 and separate published race cohort; race cohort size unresolved. See architecture-draft.md for contract fields and R01–R10.
## Next executable work
1. Run committed unit suite and record actual output.
2. Locate raw .kml.gz files and inspect actual KML structure; build adapter and fixture matching observed structure.
3. Ingest race 1, report counts, coverage, gaps and speed plausibility; retain original provenance.
4. Generate synchronized replay and readable event graph; validate gate, legs, tacks, gybes and roundings against manual examples.
5. Compare storage alternatives on identical inputs, then implement benchmark and loss accounting.
6. Update developer tutorial with dependency diagram, schema versions, test evidence and change-impact example.
## Research and decisions
See competitive-review.md, competitive-evidence-2.md, final-analysis.md, architecture-draft.md and prototype-acceptance.md. Competitor capabilities are vendor claims, not measured superiority. GPS wind inference, gap analysis and AI coaching are not unique. Moving-gate competitor support unknown. Video deferred. Wiki publishing not available through current connector; docs/index.html and docs/decisions.html retained as repository artifacts.


## Product vision and user journey
The owner races a 505 (USA 9252) and wants a same-day debrief after racing, not a generic GPS viewer. Upload own and fleet tracks, select race and boat, inspect synchronized map and time plots, identify where relative performance changed, drill into supporting evidence, and produce actionable questions for the crew. A coach must distinguish observed losses from inferred explanations. The initial motivating question is whether 9252 lost roughly a minute on leg 4 of race 1 relative to comparable boats, and where that loss accumulated. This is a hypothesis, not an established result.

## Scope and non-goals
Build greenfield around the coaching workflow. Hayling VPP is a source of original data and candidate algorithms, not the architecture to inherit. No physics VPP, no detailed spatial wind field inferred from remote weather stations, no required instrument telemetry, no video integration in first slice. Do not infer heading, true wind speed, current, or sailor intent from GPS alone. Use one empirical polar with documented population and conditions. Do not substitute a Mark 1 split ranking for official overall or race finish results.

## Architecture and data flow
1. Source inventory: race identity, sail label, source URI, immutable compressed and decompressed hashes, point count, availability and exclusions.
2. Observation adapter: original point ordinal, raw timestamp and coordinates, parsed UTC, validation outcome. Preserve raw source externally; derived tables never replace it.
3. Motion: adjacent valid observations, support interval, distance metres, speed m/s, course over ground, gap flags. Current normalization sorts and deduplicates; review whether it creates synthetic adjacency across rejected records or reversals before accepting real data.
4. Course/event layer: race boundaries, moving rabbit gate, leg boundaries, tacks, gybes, mark approaches and roundings. Stable IDs and explicit links to supporting fixes. Distinguish provisional from confirmed labels.
5. Environment: wind direction estimate, source, confidence, temporal support, alternatives and manual correction. No fabricated precision.
6. Benchmark: official overall top 15, separate race-specific published finish cohort (size unresolved), selectable individual boat. Record source URL, retrieval date, ties and exclusions.
7. Metrics: comparable-progress time gap, distance and boat lengths, VMC toward chosen target versus VMG relative to wind, speed/pointing tradeoff, maneuver entry/execution/recovery. Avoid double counting overlapping loss windows.
8. Evidence and presentation: ranked observations, uncertainty, linked plot ranges and debrief questions. Developer tutorial explains contracts, dependencies, versioning, test evidence and change impact.

## Storage decision experiment
Compare nested JSON, normalized relational/Parquet tables and a hybrid readable event export plus analytical tables. Run identical queries: locate a fix by original ordinal; retrieve all boats on leg 4; compare gap at common progress; find maneuver windows; trace a coaching claim to original fixes. Measure correctness, runtime, artifact size, memory and complexity. Graph database is optional only if evidence warrants it. Candidate Python/Polars/DuckDB/Plotly stack is not a binding selection.

## Implementation inventory and branch policy
Main contains architecture research, HTML documentation, coach/ingest.py and tests/test_ingest.py. Owner subsequently approved feature branches with validated merges to main, superseding the earlier direct-main-only instruction. Existing architecture and GPS branches have zero unmerged commits as verified before KML development.
Active branch prototype/kml-adapter:
- 3c61fb8: coach/kml.py, independent gzip/plain XML Point adapter.
- ce56f0e: tests/test_kml.py, synthetic hash/order/malformed tests.
- 45ad99d: coach/inspect_track.py, JSON inspection command.
No test execution confirmed; do not mark branch ready or merged.
Known source retrieved as base64: dhagan/hayling-vpp, main, tractrac/data/WC-Hayling-2026/race1-fleet/USA-9252.kml.gz, Git blob 88cd4ed83deaef067f8d6284ded4b1b2928dc23a. Actual decompression and counts not yet verified. Legacy graph documentation describes one Point per Placemark; adapter assumes TimeStamp/when, which must be checked against bytes.

## Reproduction and acceptance
From repository root run python -m unittest discover -s tests -v. On active branch run python -m coach.inspect_track PATH_TO_ORIGINAL_KML_GZ. Compare hashes/counts with legacy manifest, inspect rejected rows and gap distribution, verify speed units and plausible ranges. Record command, commit, input hash, actual output and failure details. Never treat a synthetic fixture as real race validation.
Next deliverable: readable actual track inventory and normalized sample, then synchronized track/speed replay. Next gate: manually verify moving start and leg boundaries; then event graph and loss accounting. Race 1 acceptance requires reproducible evidence for 9252 and comparison boats, not merely code or a diagram.

## Risk and unresolved decision log
- Exact fleet inventory, official results source and race cohort size not established.
- Rabbit selection rule and actual gate track must be verified.
- GPS-derived wind is ambiguous; uncertainty must flow into metrics.
- Comparable progress definition and treatment of mark offsets require validation.
- Current adapter does not yet preserve all source fields in derived output; source identity remains available via hashes and ordinal.
- Competitor research claims require source verification; do not claim market uniqueness.
- Wiki write capability not available through current connector; canonical Markdown remains in repo. No public visibility change authorized.
- No background worker or scheduled execution confirmed.

## Reading map
[Agent rules](../AGENTS.md) · [Architecture review](architecture-review.md) · [Detailed architecture and R01–R10](architecture-draft.md) · [Competitive review](competitive-review.md) · [Additional evidence](competitive-evidence-2.md) · [Final analysis](final-analysis.md) · [Acceptance tests](prototype-acceptance.md) · [Developer dashboard](../docs/index.html).

## Handoff maintenance
After each feature, append what changed, why, commit/branch, exact test results, actual artifact paths, unresolved defects, and the next executable step. Keep historical decisions with supersession notes rather than silently rewriting them. The handoff should let a new engineer resume without access to the conversation.


## Current checkpoint — 2026-12-23 (supersedes older status and next-step lists)
Owner authorized the incremental one-race prototype and immediate work; no merge to main, no Pages publication, and no private track exposure during this run. Existing `prototype/kml-adapter` head 85ee7ca: six regression tests passed in Actions (run 51469024652, logs checked). The branch was six commits ahead and seven behind main 4b859dd. A main-to-feature sync PR #2 was opened but connector merge/close failed on argument binding; logged-out browser could not access it. It remains open and is superseded; do not merge it as part of the new work. Established `prototype/race1-validation` from main 4b859dd, copied the six existing feature files and preserved earlier branch history; added real-file diagnostics and ambiguous duplicate suppression. Code checkpoint `bc680c3e4a71171584d0aa374eea57c9eea3eb95`: nine tests in Actions, 0.005s, OK, run 51479326980. Local nine tests, 0.003s, OK. T02–T04 completed for original Race 1 USA-9252 source. T05 full private JSON inspection regenerated; review and merge pending. [Validation evidence](validation/race1-9252.md) contains reproducible commands, source hashes, counts, exact regressions and limitations; no raw track is committed.
Next executable action: T06 inventory entire fleet and official standings, report missing coverage and obtain race-cohort-size decision; T01 still requires consolidated schema/algorithm/traceability work. Do not mark T05 or full race acceptance complete. Update public-safe dashboard with verified generic test status only. Competitive recheck of Njord and SailViewer supports R03/R04 confidence and explicit estimate labelling; no hands-on comparison. No main modifications or deployment.


## T06 checkpoint — 2026-12-23 (HST)
All 91 original fleet files from immutable private source commit dd70f52 verified against Git blob hashes, manifest content hashes, KML Race 1 document, sail labels and point count. 88 nonempty, 3 empty; 155,842 accepted fixes, 210 unsupported edges; no original tracks in Coach. Host club and class link provisional final-day scoring table (90 entries); 87 exact label matches, three reviewed country-code aliases based on sail and crew, one tracker-only entry. Official overall top 15 fixed; one empty track, 14 candidate comparisons. USA 9252 R1 rank 15 and overall rank 21; provisional race top 15 would yield 14 peers after self exclusion. Race size is explicitly configurable and not approved. See [source/coverage evidence](validation/race1-fleet.md), [fleet CSV](validation/race1-fleet-inventory.csv), and [candidate cohort CSV](validation/race1-cohort-candidate.csv). Code checkpoint d0a7b6d; GitHub Actions run 51486856320 checkout/logs verified; 18 tests in 0.015s, OK (local 18 in 0.012s, OK). No main merge or deployment. T06 only open for owner race-size choice; T05 review/merge and T01 consolidation remain open. T07 storage measurement can start on identical observation inputs without setting the race cohort; event-dependent comparisons remain blocked until reviewed events. Do not infer event coverage from file availability.


## T07 observation experiment checkpoint — 2026-12-23 (HST)
While waiting for the T06 race-size decision, ran the independent observation-level benchmark against identical integrity-verified Race 1 fixes and edges. Exact logical result parity verified twice for original fix lookup, supported fleet window, gap lookup and endpoint lineage joins. Indexed SQLite was fastest for the measured lookups/windows/gaps/joins and used least query-process RSS; Parquet/PyArrow was most compact. Compact JSON useful for readable exports; no production backend selected. DuckDB not installed; benchmark does not claim its performance. The actual real-data aggregate measurements, reproducible code and limitations are in [T07 evidence](validation/storage-observation-benchmark.md) and [measurement JSON](validation/storage-observation-benchmark.json); no raw positions or database artifacts committed. Code checkpoint 54d02b6 with optional pinned PyArrow; [Actions run 51488036097](https://github.com/dhagan/505-coach/actions/runs/51488036097) checked out exact SHA, installed PyArrow 25.0.1 and ran all 20 tests in 0.159s, OK (local 20 in 1.040s, OK). T07 only observation-phase evidence; actual event/metric queries and DuckDB/hybrid remain open. Next independent vertical slice T08 synchronized replay using supported normalized fixes/edges; T06 race-cohort-size owner decision and T05 review/merge remain open. No main merge or publication.


## T06 configurable benchmark checkpoint — 2026-12-23 (HST)
Owner delegated default selection and requested configurability. `config/analysis-defaults.json` sets independent overall and race cohort sizes to 15 each, USA 9252 as initial subject, and optional individual reference unset. CLI overrides permit changing both sizes, subject and individual reference; resolved configuration and source hashes are retained. Real Race 1 validation reproduced 14 eligible peers for each default cohort, and an independent 20/10 override with GER 9251 reference produced 19/10 candidates. [Aggregate evidence](validation/cohort-config-validation.json) preserves config provenance and source status; the host-published scoring table is still explicitly provisional. Code checkpoint d011355: 24/24 local tests passed. T06 complete; T07 partial; T08 synchronized replay next. T01 consolidation and T05 review/merge remain open. No raw tracks committed, main unchanged, no deployment.


## T08 replay checkpoint — 2026-12-23 (HST)
Implemented the private GPS-only replay generator and linked time cursor, track, speed chart, interval selection, source evidence and configurable playback/boat selection. Integrity-verified real input: three default selected boats, 5,362 fixes, 5,356 supported edges, three gaps; JavaScript model checked every exact fix and edge midpoint. 29 Python tests including Node wrapper and four JS subtests passed locally. Browser executable missing locally; added synthetic [browser workflow](https://github.com/dhagan/505-coach/actions/runs/51494887782), result pending. Code/workflow checkpoint 1227f74. See [T08 evidence](validation/replay.md); no raw coordinates or HTML committed. T08 browser validation remains open; downstream course/event linkage still to come. Main unchanged, no deployment.


**CI verification:** [regression run 51494887638](https://github.com/dhagan/505-coach/actions/runs/51494887638) checked out exact `1227f74702ce31a3896dbfd09623d68b8f244671`; 29 tests in 1.922 s, OK, including the Node wrapper. [Browser run 51494887782](https://github.com/dhagan/505-coach/actions/runs/51494887782), same SHA, passed synthetic Chromium interactive controls and mobile-width checks with zero page errors. Real-data JS model and synthetic browser checks are separate; no local real-data browser run was completed. T08 GPS replay vertical slice complete; reviewed-event linkage is downstream. T09 next. T07 remains partial; no main merge or deployment.


## T09 observed moving-guard and ten-race regression — 2026-12-24 (HST)
Owner clarified the moving viewer PIN track represents the guard boat and race opening occurs at the passage of the leeward limit point. The viewer Start item has the stationary Committee Vessel endpoint; it is a strong provisional tracked limit reference, not official mark-role certification. Same continuous supported geometry processed all ten races: nine valid dates yield unique passages with 0.66–7.44 m separation; Race 6 has signal outside tracking interval and a separate track-only recovery on July 8 14:23:02 UTC with 3.70 m separation. Race 1 geometric opening 12:12:02 UTC, 57.84 s earlier than viewer signal; AUS 9278 unique guard-match candidate (61 samples, median 7.26 m); Race 1 full fleet 83 unique candidate crossings, two multiple, five no candidate (three empty), one pathfinder candidate excluded. USA 9252 candidate 40.17 s after geometric opening. No legal/official assignment, stern offset, closure or scoring claim. 42 local tests passed; code checkpoint 0b07d53; evidence 72c1c6c. [T09 methods and evidence](validation/gate-regression.md), [ten-race regression](validation/gate-ten-race-regression.json), [Race 1 crossing evidence](validation/race1-gate-validation.json). T09 remains partial for official/reviewed start and all-race fleet validation; T10 can use candidate geometry. Main unchanged, no raw tracks committed/deployment.


**CI verification:** [GitHub Actions 51588507824](https://github.com/dhagan/505-coach/actions/runs/51588507824) checked out exact `72c1c6cbcbea6ee64b286d4f8d6f50c8b8383a9f`; all 42 tests in 0.989 s, OK. The ten-race real-data mark-opening regression was separately run privately; CI used synthetic fixtures, not raw fleet inputs. T09 official/reviewed role and start verification plus wider fleet crossing regression remain open.

## 2026-12-24 — audit and task management checkpoint
The original-design audit is recorded in work-log.md (b840324); R09 verified for current ground-track slice, R01/R02/R06/R10 partial and R03/R04/R05/R07/R08 open. The canonical task backlog was extended at 201b1d0 with environmental input inventory/adapters, fleet wind and model-current uncertainty/sensitivity, executable dashboard/tutorial and T20 sailor results workspace, dependency order and explicit exit evidence. Immediate independently startable work is T10a reviewed leg/event candidate geometry, T11a available wind/current source inventory, T16a and T20a scaffolding. Never misstate completion from a plan or publish private inputs. All work remains on prototype/race1-validation; prior 42-test and 10-race opening evidence unchanged. No implementation was changed by the task-management update.

## T11 environmental normalization checkpoint — 2026-12-24 (HST)
Owner located saved legacy current sources; approved Hayling VPP PR #3 merge despite the known pre-existing unrelated failing check. Verified current data is on Hayling VPP main at 045bb1ce. Independent 505 Coach code checkpoint 6f60d5d on prototype/race1-validation; all 35 station and 2 model files reproducibly normalized (37 artifacts, two byte-identical runs); 51 local and CI tests passed. [T11 evidence](validation/environment-source-inventory.md) includes actual source hashes, units, and limitations. T11a source recovery done, metadata review pending; T11b normalization verified, alignment and sampling uncertainty pending. No current correction or inferred wind graph yet. T10a reviewed course boundaries/leg graph is next; T11c/d depend on appropriate event/time support. User requested a stable backlog: work-log and validation evidence record individual runs, tasks.md changes only on meaningful milestones or blockers. 505 Coach main unchanged; no raw data or credentials committed.


## T10a checkpoint - 2026-12-24
Leg boundaries and the source-linked event graph are implemented for Race 1 on `feature/t10a-leg-event-graph` and cross-checked against viewer splits. USA 9252: all seven boundaries, six fully supported legs. Unreviewed, so T10a stays open. See [T10a evidence](validation/race1-legs.md). Next executable step: owner reviews the `--explain "USA 9252"` output, then T10b can use leg bounds from the graph. No raw tracks committed; main unchanged.

**Update 2026-12-24:** the owner accepted T10a as done (supersedes "unreviewed, so T10a stays open" above). T10b can use its leg bounds. T10 remains open until T10b is accepted.

## Checkpoint - 2026-12-24, merged to main
Supersedes earlier "main unchanged" and "main branch only" notes: the owner authorised merging all current work into main. T01a, T10b, T16a and T20a are merged; T10b awaits owner review. Run `view.cmd` to see everything. New analysis tasks T21-T34 are in tasks.md, from the [gap review](analysis-gap-review.md). Next executable step: T21, time and distance on each tack, using the T10b output; then T22 and T28.

## Checkpoint - 2026-12-24, tacks and headers
T21 and a first T27 are built and on the results page; owner review pending. Proposed pages and SAP ideas are in [results-pages.md](results-pages.md). Rebuild with the pipeline, then `python -m coach.results ... --tacks .private/pipeline/tacks.json`. Next executable step: T22, then T28.

## Checkpoint - 2026-12-24, places and wind shifts
T22, T23, T25, T26, T28, T29, T34 and the T27 shift response have first versions on the results page, all awaiting owner review. See the [work log](work-log.md) for tests and results. Next executable step: T24, splitting the cost between speed, distance and turns.

## Checkpoint - 2026-12-24, all first versions merged
Supersedes the checkpoint above: T24, T31, mark roundings, downwind choices, the tutorial and the any-race command are merged. Build a race with `race.cmd`. Owner review of every result is pending. Next executable step: fix the wrong mark times listed in [all-races.md](validation/all-races.md), before anything compares races.

## Checkpoint - 2026-12-24, mark times fixed
Supersedes the next step above. Mark times are fixed on `fix/mark-times`. Next executable step: tell upwind from downwind legs in races 7 to 10, where the fleet was not 1.25 times faster one way than the other.

## Checkpoint - 2026-12-24, light-wind races analysed
Supersedes the next step above. Races 7 to 10 have tack, gybe, layline and side analysis on `feature/light-wind-legs`. Next executable step: compare USA 9252 across races 1 to 5 and 7 to 10 for question 25 (T14a, T33).

## Checkpoint - 2026-12-24, races compared
Supersedes the next step above. `feature/habits` holds the comparison across races and includes `feature/light-wind-legs`. Neither is in `main`. Next executable step: check whether thresholds set on Race 1 suit light wind (races 7 to 10).

## Checkpoint - 2026-12-24, comparison merged
Supersedes the branch status above. `feature/light-wind-legs` and `feature/habits` are in `main` at `1dc53d8`; 272 tests OK, 1 skipped. The light-wind settings check is still the next executable step, but the owner has deferred it.

## Checkpoint — 2026-12-25, ChatGPT debrief planning
The ChatGPT branch was cloned from the Claude interview branch at `2f1858e2` before development. The owner restored S6 polar targets and required parity or better with the old target PDF, then pointed out that the work was not sufficiently tasked out. The canonical `tasks.md` now contains 46 question-level tickets and 20 shared engineering/acceptance tickets, grouped under T38–T48, with implementation, test cases, dependencies and open status. The previous backlog is preserved in `tasks-pre-debrief-reconciliation.md`. Planning checks verified exact question coverage and the original locked R1–H5 measurement table unchanged. The actual target PDF remains a source blocker; legacy checked-in target card is a provisional comparator only. This checkpoint is documentation only: local draft code is not accepted or represented as completed. Next executable step: T38.01–04, then ready R/E rows and T45.01. No main or Claude branch changes.

## Checkpoint — initial debrief vertical slice, 2026-12-25
Planning commit `aff1e63ce57ef006cc7357eea74064700afa57f5` preceded this implementation checkpoint. New deterministic debrief reads existing stage artifacts without modifying the event graph; 46 registry IDs, private four-column JSON/HTML, evidence pointers and artifact hashes, provisional 505 ground-polar fit and station context. Race 1 rebuilt privately from 91 original tracks in approximately 2m20s (no split-reference CSV); named Chimet station/targets were run separately. Regenerated JSON and HTML twice from the current completed artifacts; both byte-identical, 932 evidence pointers resolve, 30 Low and 16 Not enough data. This is not two full raw-track runs, a point-level audit, a validated optimum, an approved confidence rubric, or target-PDF parity. Full local suite: `python -m unittest discover -s tests -v`, 280 tests, 40.899s, OK. No CI/browser result yet. Next executable step: T38.02/03 point-level verification and cohort coverage, then per-question rules and test cases. No raw data or private report committed; main/Claude unchanged.

## Checkpoint - 2026-12-25 evening, Claude build branch
Branch `debrief-build/claude`, continued from `debrief-interview/chatgpt` at `71b89fb`. That branch and the Claude interview branch are unchanged. `main` holds the interview branch (`2f1858e`); none of the debrief code is in `main`.

- **Debrief:** one file per section in `coach/debrief_rules/`. Race 1 answers all but C2, C3 and H3. Not answered: C2 and C3 (shore stations), E17 (advice needs the owner's wording), H3 (one event only).
- **Lineage:** `python -m coach.evidence RACE TRACKS --habits HABITS` follows every answer to its track points. All ten races pass. Race 1 has 968 links, 926 to track points, the rest to published results, stations, whole-fleet rows or the comparison across races.
- **Lengths:** gains and losses are in boat lengths through `coach/lengths.py`. R1 also shows time.
- **Targets:** the owner's Hayling method, reproduced exactly from his own track steps. Over the ground in the debrief; tide removed on the separate target card only. Standing note: [plan/polars](polars/README.md).
- **Light-wind gybes:** fixed, see [evidence](validation/light-wind-gybes.md). **Overstanding:** charged at most twice what was sailed past the line.
- **Build:** `python -m coach.race TRACKS COURSE --environment FOLDER`. Wind and tide files come from `coach.environment_batch`. Race 6 uses our own start time, taken from the gate boat, because its course file is wrong. The owner approved that, and the build says so.
- **Tests:** full suite passes, see the work log for counts.

Waiting on the owner: reading the Race 1 debrief line by line (T42.02). Every answer still needs his review, so tickets say "Built, owner review", not done.

- **Decided on 25 December:** limits are in boat lengths and come from [the regatta's top three](validation/top-three-limits.md). Late is 2 lengths behind the PIN. Overstanding is a loss of 6 lengths. E16 and H2 rank by lengths. Targets come from the top 15. There is a VMG section, V1 to V3, so there are 49 questions. How sure is High, Medium or Low by a fixed rule. The 19 advice lines are approved. Rolled means bad air we had to tack out of.
- **Race 4:** USA 9252 was the pathfinder, from the published list in `research.md`. That is why its start has no answers.
- **Tracks and hotspots:** `tracks.html` in each race folder, linked from the debrief.
- **Wind by side (C3):** tested and does not work, see [wind-by-side](validation/wind-by-side.md).
- **Dashboard:** `python -m coach.status`. **Tutorial:** [docs/debrief-tutorial.md](../docs/debrief-tutorial.md). **Snapshot of today:** `artifacts/2026-12-25/`.

**Other regattas:** the owner wants to load more events one day (25 December). Keep new work free of anything only true at Hayling. Per event: tracks, course files, results, wind stations and tide, the top three that set the limits, and the start rule. Today the limits in `config/` are Hayling's top three, and Chimet is the first choice of station in `coach/targets.py`. A database is not needed until questions run across events; SQLite is the first to try.

**Speed:** a race build reads the raw tracks once and saves a checked copy beside the build (`tracks/`, private). Every stage still hashes the original files. Race 1 went from 1 min 52 s to 1 min 29 s on a busy two-core machine, with identical stage files. Vectorizing comes next, if wanted.

Next: go through Race 1 line by line with the owner.

## Checkpoint - 2026-12-27
Run everything with `sh run.sh`; see [RUNBOOK.md](../RUNBOOK.md). `coach/summary.py` is a prototype of the short report, waiting for the owner. Requirements, sides by leg and the review are in `artifacts/2026-12-27/`. Next: the owner reads one race of the short report, then settle the two conflicts listed in its requirements note.

**27 December, research:** `research.md` section 14 holds what repeats, clean air and mark approaches. Next step if the owner approves: build 14.7 into `coach/` and `run.sh`, starting with the last 20 lengths to each mark. Remake the PDFs to pick up the Chimet wording.

**27 December, evening:** N19 to N42 are built except as noted in `artifacts/2026-12-27/REQUIREMENTS.md`. Next: try `sh run.sh fetch` against TracTrac on the owner's computer, then get each new day's wind without editing the source list. Not merged into `main`.
