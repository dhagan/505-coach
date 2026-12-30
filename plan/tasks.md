# Tasks

What is left to build, from the approved [requirements](requirements.md). Finished work is below, one line each. The earlier version, with every acceptance test, is in [artifacts/2026-12-30/before/tasks.md](../artifacts/2026-12-30/before/tasks.md).

## Before 1.0

| Ticket | Code | Work | Done when | Status |
|---|---|---|---|---|
| T50.01 | `route.py` | Blue line: the estimated fastest route from where we were, on every beat and run | Drawn on all ten races. Says "can't tell" where too few boats sailed. The owner likes it | Built, owner review |
| T50.02 | `debrief.py`, `targets.py` | Top ten in the full debrief, VMG and targets | No "top 15" left. Thin wind bands say so | Open |
| T50.03 | `habits.py`, `questions.py` | Habits and saved questions count edges | No legs added together | Open |
| T50.04 | `summary.py` | "Trends" as the name, and "angle" only for the wind | The report check finds no other use | Built, owner review |
| T50.05 | `summary.py` | An asterisk on leg totals that hold a doubtful edge | Shown on page 1 | Built, owner review |
| T50.06 | `maneuvers.py` | Use the missed tacks and gybes fix (branch `work/turns`) | The owner says yes. All ten races rebuilt | Open. Changes numbers |
| T50.07 | `fetch.py` | Get tracks from TracTrac for real, on the owner's computer | One race downloaded and built | Open. Needs the owner |
| T50.08 | none | Owner reads Race 1 line by line | Each line agreed or corrected | Open. Needs the owner |

## Maybe later

Clean air on the beats. Other start types than the gate. French Nationals 2025, when the tracks are downloaded.

## Finished tickets

| Ticket | Code | Work | Checks | Status |
|---|---|---|---|---|
| T39.R1 | `places.py` | Calculate official/GPS finish and winner gap; build each mark's place and gap from valid same-mark crossings; distinguish missing/ambiguous finishes. | Tie, missing mark, unmatched official result and staggered mark passages; show each mark and source. | Built, owner review |
| T38.R2 | `start.py` | Read gate-open/crossing times, rank and ratio to own settled speed; identify gate candidate uncertainty. | Early/late crossing, missing crossing, zero settled speed and unresolved geometry. | Built, owner review |
| T38.R3 | `start.py` | Freeze starting-neighbor set, calculate signed relative progress at 60/120 s after own crossing and BL. | Neighbors starting at different times, gaps at checkpoints, gain vs loss. | Built, owner review |
| T38.R4 | `legs.py, places.py` | Compare leg-1 mark rank and time with both cohorts; rank first because gate start times differ. | Staggered starts, missing mark and split; no contradictory verdict. | Built, owner review |
| T38.R5 | `topcone.py, places.py` | Report 300 m and final tenth straight-upwind gain/place, make straight-upwind result decisive; retain provisional threshold. | Different sailed distances, incomplete cone, disagreement between two measures. | Built, owner review |
| T38.R6 | `roundings.py` | Report entry/exit cost per mark with validity and approximately 2 s resolution; no false precision. | Clean vs slow rounding, gaps and sub-resolution difference. | Built, owner review |
| T38.R7 | `straightline.py` | Summarize clear upwind speed, side-specific wind angle and upwind projected VMG; label ground motion and coverage. | Opposite tacks, missing wind, gap, units. | Built, owner review |
| T38.R8 | `straightline.py` | Summarize downwind speed, side-specific angle and progress, with sparse-run evidence. | Single gybe, no valid blocks, distinct port/starboard. | Built, owner review |
| T38.R9 | `turncost.py` | Count tacks/gybes, calculate usual separate costs using complete entry-to-exit events. | Incomplete turn, gap, overlapping turns, sample counts. | Built, owner review |
| T39.L1 | `start.py` | Summarize gate timing distributions for each leader cohort and own percentile; retain observed/total counts. | Disjoint/coincident cohorts, missing crossings, provisional GPS rank. | Built, owner review |
| T39.L2 | `courseside.py, gybes.py` | Build same-leg signed side summaries and private overlay of own tracks versus each cohort, with gaps broken. | Left/right orientation on beat/run, shared flag and missing leg. | Built, owner review |
| T39.L3 | `places.py` | Compute matched-progress deltas between successive leg tenths; identify strongest leader gain, not absolute gap. | Lead changing by tenth, missing intermediate passage, no invented BL. | Built, owner review |
| T39.L4 | `topcone.py` | Aggregate approach side, tacks remaining, time/place delta from cone entry by cohort. | Missing cone, different side, fractional median tacks. | Built, owner review |
| T39.L5 | `tacks.py, gybes.py` | Per-leg distributions of count by cohort; include zero only for fully supported intervals. | Zero versus unknown, missing leg, incomplete turn. | Built, owner review |
| T39.L6 | `gatechoice.py` | Count each downwind gate choice by cohort, oriented looking downwind. | Both gates, unknown mark, opposite orientation. | Built, owner review |
| T39.L7 | `courseside.py` | Pair the same leader's first and second beat; compare same/opposite side and support. | Unpaired boats, neutral side, missing beat. | Built, owner review |
| T43.C1 | `environment.py, conditions.py` | Select named station and match start/finish times, calculate speed trend; expose age/location/source. | Stale observation, missing end, station disagreement. | Built, owner review |
| T43.C2 | `windcheck.py, tacks.py` | Compare circular wind direction change at station with fleet shifts; abstain when inconsistent. | 359-to-1 crossing, missing fleet, direction disagreement. | Built, owner review. Answers only where stations and fleet agree: Races 5, 6 and 10 |
| T43.C3 | `environment.py` | Define on-course measurement requirements; return not enough data with reason when only shore station available. | Shore-only data, conflicting observations, no unsupported spatial inference. | Built, owner review. Says not enough data in all ten races, as expected without wind on the course |
| T43.C4 | `environment.py` | Extract dated current model vectors over course and time; compare spatial projection along course with model uncertainty. | Uniform flow, opposite gradients, missing grid/time; never call model observed. | Built, owner review |
| T38.E1 | `start.py` | Quantify gate timing and crossing speed versus both cohorts; no implication late automatically wrong. | Late-fast, early-slow, missing group. | Built, owner review |
| T40.E2 | `start.py` | Identify nearby starting boats ahead after 120 s; quantify loss only with valid paired support, avoid claiming intent. | Passing neighbors, no neighbors, missing 120 s. | Built, owner review. The start only, as the owner wants |
| T40.E3 | `start.py, turncost.py` | Compare first-tack timing and supported progress cost with group; say early tack, not forced. | Earlier/later/null, unsupported counterfactual, GPS gaps. | Built, owner review |
| T38.E4 | `tacks.py, windcheck.py` | Aggregate time on clearly evidenced headers by side; do not classify weak shifts. | Header/lift, ambiguous wind, no interval. | Built, owner review. Mostly "can't say": stations do not back the shifts |
| T38.E5 | `tacks.py` | Compare tack count per beat with comparable leader distribution; preserve incomplete-leg uncertainty. | Zero valid tacks, gap, cohorts disagree. | Built, owner review |
| T40.E6 | `courseside.py, laylines.py` | Propose corner definition and validate edge reached well before mark, then losing-side evidence; threshold owner review. | Early corner, late layline, edge on winning side, threshold boundary. | Built, owner review |
| T40.E7 | `straightline.py` | Compare upwind angle AND projected progress by wind/side; separate low after mark from steady sailing. | Fast-low, slow-pinching, no angle, rounding-window case. | Built, owner review |
| T38.E8 | `laylines.py` | Count supported overstands and time/distance past line; count only a loss of 6 BL or more (owner). | Short, long and uncertain overstands; no false precision. | Built, owner review |
| T38.E9 | `topcone.py` | Compare own remaining tacks from 300 m to each cohort, supported cone only. | Extra tack, equal, missing cone, threshold marked proposed. | Built, owner review |
| T40.E10 | `roundings.py` | Compare width in, width out and exit speed separately per mark versus groups; propose reviewable rule. | Wide-fast, narrow-slow, absent exit, 2 s uncertainty. | Built, owner review |
| T40.E11 | `gatechoice.py` | Compute alternate-gate supported advantage under estimated wind; state uncertainty and no causal claim. | Equal splits, conflicting wind, no alternate sample. | Built, owner review |
| T40.E12 | `straightline.py` | Compare downwind angle AND progress by side/wind; distinguish too high/low from fast/slow. | High-fast, low-slow, no matched wind. | Built, owner review |
| T38.E13 | `gybes.py` | Compare gybe count per run, only fully observed legs. | Zero versus missing, incomplete run, cohort disagreement. | Built, owner review |
| T38.E14 | `gybes.py` | Compare chosen side where a clear supported side advantage exists; abstain if indistinguishable. | Both sides equal, winning side, losing side, missing data. | Built, owner review |
| T38.E15 | `turncost.py` | Compare individual complete turn costs against own usual same-type cost; evaluate resolution and proposed slow threshold. | 4 m tack / 10 m gybe uncertainty, isolated outlier, sparse baseline. | Built, owner review |
| T41.E16 | `timesplit.py` | Partition errors into nonoverlapping windows, rank by boat lengths; expose residual and unallocated costs. | Overlapping turn/rounding/side losses, zero, negative gain, missing baseline; conservation. | Built, owner review |
| T41.E17 | `debrief.py` | Version fixed advice keyed by error; owner approves exact boat-park wording and trigger before release. | Unknown error, no evidence, competing advice; never generate free text via AI. | Built, owner review. Lines approved |
| T44.H1 | `habits.py` | Classify inversion by overall leaders' race ranks versus their event mean; exclude confirmed inverted races from recurring mistakes, report missing coverage. | Five leaders >10 below average, exactly 10, missing rank can change classification. | Built, owner review |
| T44.H2 | `habits.py, timesplit.py` | Rank recurring errors by usual cost in boat lengths after inversion exclusion, using nonoverlap ledger. | Single recurrence, tied costs, missing cost, inverted race. | Built, owner review |
| T44.H3 | `habits.py` | Produce race/event time series and slope only with enough independent events; do not claim same-day improvement. | Multiple races same day, missing event and true independent-event trend. | Built, owner review. No answer yet: needs three events, we have one |
| T44.H4 | `habits.py` | Find repeated strengths separately from mistakes with day/race dependence and valid peers. | Repeated positive/negative, insufficient evidence, inversion treated explicitly. | Built, owner review |
| T44.H5 | `habits.py` | Choose at most two practices from H1/H2 and approved advice; no chronic label for one day. | Zero/one/three recurring mistakes, cost ties, rejected advice. | Built, owner review |
| T49.V1 | `debrief_rules/vmg.py` | Compare upwind VMG with each top 15 group in the same minute, leg and tack; say the boat lengths. | Clear, level, too few tacks, no leaders, tide-corrected input refused. | Built, owner review |
| T49.V2 | `debrief_rules/vmg.py` | The same downwind. | As V1. | Built, owner review |
| T49.V3 | `debrief_rules/vmg.py` | Split a clear VMG gap into speed and angle. | Speed only, angle only, both, no clear gap. | Built, owner review |
| T47.P1 | `targets.py` | Build observed candidate curves by race/event, wind band and side from maneuver-free matched data; show angle, SOG, VMG, tack/gybe angles only when supported. | Sparse band, unsupported side/reaching, no extrapolation, separate cohorts and official coverage. | Built, owner review |
| T48.P2 | `targets.py` | Fit within boat-race with connected supported angle bins; evaluate observed target and ±1/2/3°; identify optimum only when supported. | Flat curve, boundary maximum, disconnected bins, unsupported angle. | Built, owner review |
| T48.P3 | `targets.py` | Match own clear blocks to leader references by time/leg/side/wind; derive speed/angle/VMG delta and disjoint progress deficit in BL. | No contemporaneous match, overlapping windows, current sensitivity, no circular training. | Built, owner review |
| T47.P4 | `targets.py` | Measure boat/race/day coverage, hold out whole race and boat, report errors and source age/current uncertainty; flag sparse data. | Single race, leakage, missing wind, wind source conflict, two-race 18 kn band. | Built, owner review |
| T38.01 | Existing event graph | Inventory every producer and field, preserve schema and version the debrief question registry. | All 46 unique IDs exactly once, requirements/spec reconciliation, no graph mutation. | Done: 49 IDs once each, checked against the requirements and specification by a test |
| T38.02 | T38.01 | Evidence adapter: source hash, artifact path, JSON pointer, point ordinal/time interval, units and coverage. | Resolve every numeric claim through artifacts to original fixes; reject incomplete provenance. | Built, owner review. All ten races pass |
| T38.03 | T38.01 | Select published top 15 race and event cohorts independently; tracked count separate from official membership; GPS fallback explicitly provisional. | Synthetic official/GPS disagreement, missing finish, own-boat exclusion for comparisons. | Built, owner review |
| T38.04 | T38.02–03 | Template registry with deterministic answers, missing reasons, signed distances in BL (5.05 m). | Same input yields byte-identical JSON; positive, negative, equal and unknown conditions. | Built, owner review |
| T41.01 | E16 | Shared interval attribution ledger and residual accounting. | Disjoint intervals, conservation, per-event cost audit. | Built, owner review |
| T41.02 | E17 | Owner-approved fixed advice and review record. | Explicit wording approval; unapproved advice withheld. | Done: owner approved the 19 lines |
| T42.01 | T38.02 | Define confidence rubric based on coverage, resolution, source quality, agreement and held-out error. | Owner approval, conflict/sparse/gap tests; no unreviewed High/Medium. | Done: owner approved the rule |
| T42.02 | Question tickets | Review every Race 1 line against underlying evidence, reconcile discrepancies, record owner acceptance per ID. | 46 owner-reviewed dispositions, unresolved values withheld. | Open — owner gate |
| T43.01 | T11b/T37 | Wire normalized station/current inputs, source inventory, time matching and coverage. | Reproducible same-race alignment, staleness, missing sources, circular wind. | Built, owner review |
| T44.01 | H1 | Multi-race artifact inventory and event grouping, official ranks / fallback policy, inversion filter. | Verify historical Race 9 candidate and Race 2 ambiguity; missing ranks explicitly unresolved. | Built, owner review |
| T45.01 | T38.01–04 | Deterministic four-column HTML and JSON, S1–S6, private same-day entry point, evidence links. | Synthetic desktop/mobile browser, no raw coordinates in committed fixtures. | Built, owner review |
| T45.02 | L2, T45.01 | Private overlay for L2; optional hotspots only after core acceptance. | Gaps broken, leg/correct cohort selectable, track orientation and evidence. | Built, owner review. Tracks and hotspots are a page in every race build |
| T47.01 | T43.01, T38.03 | Recover legacy fitted-polar and target-card methods, exact target PDF inventory and version. | Source hashes, comparison matrix, PDF absent explicitly blocks formal parity. | Built, owner review. Method rebuilt and his cards reproduced exactly. Owner named the SVG cards as the reference; no PDF exists |
| T47.02 | P1/P4 | Build leakage-free sample extraction, repeated-boat weighting and fit validation. | Holdout race/boat, sparse bands, uncertainty and model-current sensitivity. | Built, owner review |
| T48.01 | P1/P2 | Produce one consistent polar diagram and per-event/per-race printable card: wind rows, targets, tacking/gybing angles, separate sides/cohorts. | Numeric agreement with data and diagram, render and inspect PDF, explicit unsupported cells. | Built, owner review |
| T48.02 | P2/P3/P4, T48.01 | Compare actual legacy PDF page-by-page and measure fit improvement, reconcile all missing fields. | At least parity on content/presentation and demonstrated holdout performance; exact PDF and owner approval required. | Built, owner review. Matches the SVG cards field by field |
| T46.01 | T45.01 | Run all unit tests and synthetic workflow/CI, validate locked measurement table unchanged. | Exact command, count, failures and CI commit recorded. | Done: 559 tests pass, and the GitHub test and page checks pass at `5bd8b1f` |
| T46.02 | All question tickets | Run Race 1 twice from original private tracks, verify evidence, timing and deterministic bytes. | No mixed stale artifacts; matched outputs, 46 explicit dispositions. | Done: Race 1 built again from raw tracks in a clean copy on 27 December, debrief identical byte for byte. The work log records the same for nine races on 25 December |
| T46.03 | T46.02 | Find and regress all ten race datasets, including light-wind R7–R10 and R6 track-only opening; run same-day timing. | Per-race failures/gaps, performance budget, no hidden skip. | Part done: all ten races build, Race 6 on our estimated start. A race takes 1 to 4 minutes to build. The time from the finish to the report, with the download, is not measured |
| T46.04 | T42.02, T48.02, T46.03 | Final acceptance checkpoint, update handoff and work log, review with owner. | No merge to main without validated approval; release gaps listed. | Open |
