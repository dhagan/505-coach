# Engineering tasks
Canonical actionable backlog. Architecture: architecture-draft.md. History: work-log.md. Handoff: handoff.md. Check off only with evidence.

## P0 — current
- [ ] T01 Expand architecture draft into consolidated factual specification; preserve R01–R10; add schemas, algorithms, evidence, diagrams, quantitative acceptance and traceability.
- [x] T02 Execute existing ingestion and KML regression tests; [6 original and 9 current tests passed in GitHub Actions](../../../plan/validation/race1-9252.md).
- [x] T03 Decode original Race 1 USA-9252 KML gzip; verified timestamp structure, hashes, counts and gaps in [validation evidence](../../../plan/validation/race1-9252.md).
- [x] T04 Inspect invalid/duplicate/reversed timestamps and adjacency; conflicting duplicate motion suppressed; synthetic and one-track validation completed in [evidence](../../../plan/validation/race1-9252.md).
- [ ] T05 Readable inspection output generated and validated; review/merge of successor branch prototype/race1-validation remains pending (no main merge authorized during this run).
- [x] T06 [Full fleet inventory and host-published results reconciliation verified](../../../plan/validation/race1-fleet.md); independent overall/race cohort sizes default to 15, configurable subject and optional individual reference; [config validation](../../../plan/validation/cohort-config-validation.json). Scoring source remains provisional; event support is a downstream gate.

## P1 — one-race vertical slice
- [ ] T07 [Observation-level nested JSON, indexed SQLite, and Parquet/PyArrow benchmark measured with exact parity](../../../plan/validation/storage-observation-benchmark.md); reviewed event/metric query comparisons and DuckDB/hybrid evaluation remain pending.
- [x] T08 [Synchronized track and speed replay implemented; real-data model and synthetic browser CI verified](../../../plan/validation/replay.md) (R01,R09); reviewed-event linkage downstream.
- [ ] T09 [Tracked guard/limit geometry verified in ten-race opening regression; Race 1 fleet crossing candidates implemented](../../../plan/validation/gate-regression.md) (R06). Official SI, nomination, closure and reviewed crossings pending; Race 6 source signal conflict explicitly recovered as candidate.
- [ ] T10 Infer and manually review legs, tacks, gybes and roundings (R05); emit human-readable, versioned event graph with supporting source ordinals.
- [ ] T11 Integrate environmental context and evaluate fleet wind inference and uncertainty (R04/R09); use current predictions as explicitly uncertain context, not GPS-derived truth.
- [ ] T12 Build empirical polar and benchmark cohorts (R02).
- [ ] T13 Compute comparable-progress gaps and nonoverlapping loss windows; test 9252 Race 1 leg 4 hypothesis (R03).
- [ ] T14 Generate ranked evidence and answer the debrief questions (R07); built through T38-T46.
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
| T01a Requirements traceability — DONE ([matrix](traceability.md)) | P0 | Existing audit | Every R01–R10 and new environment/UI acceptance item maps to task, test and artifact; reconcile race cohort default and numerical tolerances |
| T10a Leg boundaries and event graph — DONE, owner accepted 2026-12-24 ([evidence](../../../plan/validation/race1-legs.md)) | P0 | T06, provisional T09 | Race 1 reviewed legs and leg/event evidence JSON, explicit unresolved boundaries |
| T10b Maneuver and rounding phases — IMPLEMENTED; owner review pending ([evidence](../../../plan/validation/race1-maneuvers.md)) | P0 | T10a | Manually reviewed tacks, gybes, composite roundings, phase boundaries, unit tests and source IDs |
| T11a Inventory measured/forecast environmental sources — SOURCES VERIFIED; metadata review pending ([evidence](../../../plan/validation/environment-source-inventory.md)) | P0 | None (can proceed independently of T10) | 35 weather CSVs and manifest verified; locate and hash previously downloaded current data; document source, station/model, temporal and spatial coverage, units, direction convention, time zone, quality and gaps; report missing sources rather than assume coverage |
| T11b Environmental adapters — NORMALIZATION VERIFIED; alignment pending ([evidence](../../../plan/validation/environment-source-inventory.md)) | P0 | T11a | Normalize available measured wind and modeled/predicted tidal-current vectors into distinct UTC, georeferenced versioned artifacts; test conventions, alignment, coverage and missing inputs |
| T11c Fleet-derived wind graph (needed by T27) — PARTLY; check against wind stations built, graph not built ([evidence](../../../plan/validation/race1-windcheck.md)) | P0 | T10a, T11a | Compare defensible inferred directions/shifts against context where supported; store uncertainty, alternatives, support, manual corrections; abstain where unsupported |
| T11d Current sensitivity | P1 | T11b, T10a | Compare ground-based and model-current-adjusted estimates with uncertainty; document assumptions and avoid claiming measured current/through-water speed; GPS-only outputs remain valid when current is unavailable |
| T12a Empirical polar | P1 | T10, T11 | One supported polar with sample counts, condition bins, quantiles and holdout evaluation; explicit unlabeled/unknown wind-speed bins, not invented true-wind speed |
| T13a Gap and attribution — PARTLY; leg time split into distance, speed and turns under T24 | P1 | T10, T12; T11 for wind/current-dependent quantities | Time/metres/boat lengths at comparable progress, intra-leg hotspots, leg reconciliation and residual, distinct VMC/VMG; separate observable loss from uncertain attribution. Verify Race 1 leg 4 hypothesis without assuming answer |
| T14a Evidence-ranked debrief — PARTLY; ranks costs that repeat across races, no crew questions yet ([evidence](../../../plan/validation/across-races.md)) | P1 | T13 | Ranked observations, evidence IDs, alternative explanations, confidence and crew questions |
| T16a Actual developer dashboard — SCAFFOLD DONE; environment stage now runs ([evidence](../../../plan/validation/dashboard.md)) | P0 scaffold; P1 integration | T01a; each stage manifest | Per-stage status, inputs/outputs/hashes, schema/config/revision, tests, timings, dependencies and private evidence links, generated from real run metadata; no static success claims |
| T16b Executable developer tutorial — BUILT; does not cover T13a ([evidence](../../../plan/validation/tutorial.md)) | P1 | T16a, T10b, T13 | Change threshold; show dependency invalidation, regenerate, diff, CI/tests and resulting evidence; runnable example, not prose-only |
| T20a Results UI scaffold — DONE; owner review pending ([evidence](../../../plan/validation/results-ui.md)) | P0 | T01a, T08 | Private navigation and shared selection; use fixture/explicit unavailable states until analytical outputs are ready |
| T20b Core sailor views | P1 | T10–T13, T20a | Race/boat/reference selector, standings and splits, synchronized track/time/event/evidence, cumulative and intra-leg gap plots in seconds/metres/boat lengths, maneuver and rounding comparisons, gate, wind/current provenance and polar; browser interactions and missing-state tests |
| T20c Ranked results/debrief UI | P1 | T14, T20b | Click each hotspot/finding to drill into the exact interval, metric, uncertainty and underlying evidence; results not inferred sailor intent |
| T15a End-to-end timing — PARTLY; one command builds any race, Race 1 took 97 s; wrong mark times fixed ([evidence](../../../plan/validation/all-races.md)) | P1 | T14, T20 | Measure actual private upload-to-debrief on Race 1, record hardware, inputs, timing and failures |
| T17a Competitor capability matrix | P1 | T01a; T20 for controlled review | Map Njord, SailViewer, SAP, Outsail, SailSix capabilities to tests/evidence; where practical compare same input. Mark vendor claims, untested gaps and explicitly deferred video/sensor features separately |
| T19a Release acceptance | P1 | All required first-slice gates | Audit R01–R10 with working UIs and test evidence; fail incomplete requirements; separately review ten-race gate opening vs full-fleet starts and regatta expansion; approve merge only after validation |

### Sailing analysis tasks added 2026-12-24

Specified as R11 in [specification-archive.md](specification-archive.md), from the [analysis gap review](analysis-gap-review.md). Every measure is per boat, shown beside the overall and race top 15 with contributing boats and sample size, traced to source fixes, and "unknown" where unsupported.

| Task | Priority | Depends on | Exit evidence |
|---|---|---|---|
| T21 Time and distance on each tack — IMPLEMENTED; owner review pending ([evidence](../../../plan/validation/race1-tacks.md)) | P0 | T10b | Port, starboard, maneuvering and unknown time and distance, per leg and for the race; parts sum to the leg total |
| T22 Straight-line performance per tack — FIRST VERSION; owner review pending ([evidence](../../../plan/validation/race1-straightline.md)) | P0 | T10b, T21 | Speed, angle and progress on port and starboard, upwind and downwind, maneuvers excluded; shows whether a boat is weaker on one tack |
| T23 Maneuver loss — FIRST VERSION; owner review pending ([evidence](../../../plan/validation/race1-turncost.md)) | P0 | T10b | Metres and seconds lost against a declared before/after benchmark; entry, minimum and exit speed; turn rate; port-to-starboard against starboard-to-port; overlaid tracks; ranked, with counts. Feeds T13a without double counting |
| T24 Distance sailed — FIRST VERSION; owner review pending ([evidence](../../../plan/validation/race1-timesplit.md)) | P1 | T10a | Distance sailed against leg length and cohort; extra metres per leg |
| T25 Rank and places gained — FIRST VERSION; owner review pending ([evidence](../../../plan/validation/race1-places.md)) | P1 | T10a | Rank at each mark, places gained per leg, and best boat in each tenth of a leg; mark ranks reconciled with viewer splits |
| T26 Start performance — FIRST VERSION; owner review pending ([evidence](../../../plan/validation/race1-start.md)) | P1 | T09 | Seconds after the gate opened, position along the gate, speed at crossing, gap to the leader at the start and 30, 60 and 120 s later, time to first tack |
| T27 Headers and lifts (owner priority) — FIRST VERSION; owner review pending ([headers](../../../plan/validation/race1-tacks.md), [response to shifts](../../../plan/validation/race1-shifts.md)). Race 1 leg 4 headers are doubtful: [wind stations do not back them](../../../plan/validation/race1-windcheck.md) | P0 | T11c, T21 | Share of time on the lifted tack, and response to shifts; for each tack, shown on the track and in words: "we think you were on a header for about this long"; abstains when shifts are unsupported |
| T28 Laylines and overstanding (owner priority) — FIRST VERSION; owner review pending ([evidence](../../../plan/validation/race1-laylines.md)) | P0 | T10b, T22 | Owner questions: how many times did we overstand, and for how long? Count and duration of each overstand, extra metres and seconds, and the same for the cohort. Short overstands are not important: below a configurable threshold they are left out of the count and findings but kept in the evidence. Laylines come from the boat's own and the fleet's angles at that time, with uncertainty; a late shift is distinguished from overstanding where supported |
| T29 Side of the course — FIRST VERSION; owner review pending ([evidence](../../../plan/validation/race1-courseside.md)) | P1 | T21 | Time and distance left and right of the rhumb line, compared with boats that gained and lost |
| T30 Two-boat comparison | P1 | T21 | Gain or loss between two chosen boats, split into forward, sideways and toward-the-mark parts |
| T31 Sustained speed — FIRST VERSION; speed spread not built, owner review pending ([evidence](../../../plan/validation/race1-heldspeed.md)) | P2 | T10a | Best speed held for 10, 20, 30 and 60 s, and speed spread; nothing shorter than the fix spacing supports |
| T32 Shared analysis filters | P1 | T20a, T21 | One control for upwind/downwind, port/starboard and maneuvers in or out, applied to every results view |
| T33 Several races combined — FIRST VERSION; owner review pending ([evidence](../../../plan/validation/across-races.md)) | P2 | T19a | The same measures across races, to separate habits from one-off results |
| T34 Top of the cone (owner priority) — FIRST VERSION; owner review pending ([evidence](../../../plan/validation/race1-topcone.md)) | P0 | T10b, T21, T28 | The last 300-400 m to the windward mark (distance configurable): did we enter from the left or the right, looking upwind; and how did we do from there to the mark: time, distance, tacks, overstand and places gained or lost, against the cohort and against boats entering from the other side |
| T35 Specify the new analyses | P0 | T21-T34 defined | R11 in the specification, with every task above mapped to a requirement. DONE |
| T36 GitHub build and page checks — DONE | P1 | T16a, T20a | Every push builds the results, replay, dashboard and home pages from made-up data and checks them in a browser at desktop and phone width; fails if private tracks are committed |
| T37 Deep search for other wind sources (owner request) — DESK SEARCH DONE; requests to people and testing open ([evidence](../../../plan/validation/wind-source-search.md)) | P0 | T11a | Every source beyond the five Solent stations listed with coverage of the race days, detail and access; the useful ones tested against the stations before use; wind log and station 418 requested by the owner |

Build order: T21, T22, T28, T34, T23; T11c alongside, then T27; T32 connects them to the results screen. The rest feed T13, T14 and T20b.

### Debrief tasks added 2026-12-25

From the owner's interview: [requirements.md](../../../plan/requirements.md), worked out in the [specification](../../../plan/specification.md). Question IDs such as E6 are the debrief's.

| Task | Priority | Depends on | Exit evidence |
|---|---|---|---|
| T38 Debrief rules and words | P0 | T21-T34 | One versioned file of rules and sentences; code that turns the measurements into question, answer, how we know and how sure; byte-identical on a second run; "not enough data" tested for every question. Answers all questions marked Ready in the specification |
| T39 Result and leaders (R1, L1-L7) | P0 | T38 | Gap to the winner at each mark; the leaders' start, sides, gains, top of the cone, turns and gate summed up; their tracks drawn over ours for each leg |
| T40 Missing mistakes (E2, E3, E6, E7, E10, E11) | P0 | T38 | Rolled at the start, early first tack, banged a corner, low just after a mark, wide at a mark and wrong gate, each with a made-up case that triggers it and one that does not |
| T41 Biggest mistake and the fix (E16, E17) | P0 | T38, T40 | Mistakes ranked by boat lengths with no loss counted twice, the rest shown as "can't explain"; advice list approved by the owner |
| T42 How sure | P0 | T38 | A simple page to mark answers right or wrong; a rule that turns the checks into High, Medium, Low or Not enough data for each question. Needs the owner's time |
| T43 Wind and tide (C1-C4) | P1 | T38, T11b, T37 | Station wind and modeled tide in plain words, naming the source; C3 says "not enough data" without a better source |
| T44 Habits (H2-H4) | P1 | T38, T33 | Inverted races named and not counted in the final mistakes, though each still gets its own debrief; largest repeating cost, trend over time, and what we do well |
| T45 Debrief page | P0 | T38 | One page, S1 to S5 in order, one line per question, readable on a phone; hotspots on the track, where we gained or lost, are a maybe for the owner to decide; GitHub page check covers it with made-up data |
| T46 Race 1 debrief acceptance | P0 | T39-T42, T45 | The owner reads the Race 1 debrief and agrees or corrects each line |

Build order: T38, T45, T39, T40, T41, T42, then T43 and T44. T46 last.

### Execution and reporting policy

- Keep this backlog stable. Update task scope, priority, dependencies, acceptance criteria or meaningful status/blocker milestones only; record individual execution runs and numerical test results in the work log and linked validation evidence, not here.

- Immediate order: T10a/T10b events; independently start T11a/T11b source inventory/adapters, T16a and T20a scaffolding. Then connect T11c/d → T12 → T13 → T14 → T20b/c → T15 → T19 (T17 comparison alongside). T05 review/merge and T07 final storage experiment remain separate gates; T09 official review remains open. Parallel execution is an option only for independently authorized work, not a claim that background workers are running.
- Store implementation status and verification evidence with each task: dependencies, output contract, branch/commit, exact unit/regression/browser and real-data result, artifact path, blocker, next action. Use `plan/work-log.md` chronologically for decisions and failed attempts, `plan/handoff.md` for the resume checkpoint, and eventual T16a dashboard for an automatically generated view of the same status.
- Do not mark T11, T16, T20, or R01–R10 accepted from plans alone. Keep unsupported environmental channels explicit and optional for GPS-only metrics. Do not publish private tracks or change main without the agreed validation/merge gate.
