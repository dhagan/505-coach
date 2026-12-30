# Specification before the debrief rewrite

Replaced on 2026-12-25 by [specification.md](../../../plan/specification.md), which holds only what applies to the debrief. Kept in full because the tasks and evidence cite its IDs, such as R11.8 and D01. Work already built still follows it.

---

Normative requirements. Design rationale and candidate methods: [architecture-draft.md](architecture-draft.md). Backlog: [tasks.md](../../../plan/tasks.md). SHALL denotes required behavior; TBD denotes unresolved parameters.

| ID | SHALL | Acceptance |
|---|---|---|
| R01 | Synchronize map, time plots, event selection and evidence | Selecting an event selects identical time interval in all views |
| R02 | Compare against published overall and race cohorts (independent configurable top-N, default 15 each) and selectable boat | Match published membership; disclose missing tracks and source status |
| R03 | Report comparable-progress gaps in seconds, metres and boat lengths; distinguish target-relative VMC from wind-relative VMG | Reconcile segment and leg losses without double counting; declare reference and length |
| R04 | Expose wind source, support, uncertainty and manual correction | Ambiguous wind remains unknown; no unsupported true wind speed |
| R05 | Analyze tack, gybe and rounding entry, execution and recovery | Link phases to original fixes and matched comparison baseline |
| R06 | Analyze moving rabbit gate independently of fixed-line starts | Verify candidate against official rule and track geometry; flag unresolved crossings |
| R07 | Rank coaching findings and generate debrief questions | Every finding links to metrics, confidence and alternative explanations; no inferred intent |
| R08 | Support same-day upload-to-debrief | Measure end-to-end elapsed time; numeric target TBD |
| R09 | Support GPS-only workflow; richer sensors optional | Missing heading, water speed and wind sensors do not block supported ground metrics |
| R10 | Expose developer dashboard and reproducibility tutorial | Show versions, dependency hashes, tests and change impact |
| R11 | Report the sailing analysis measures a crew expects in a debrief | Each of R11.1-R11.14 is shown for the subject and both cohorts, traced to source fixes, or marked unknown with a reason |

## Data and integrity
- Preserve original source bytes, hashes, source identity and zero-based point ordinal.
- Normalize timestamps to UTC; validate coordinates; explicitly report rejected records, duplicates and gaps.
- Do not calculate supported motion across unresolved gaps.
- Every derived event and metric SHALL identify source observations, method/version, units and uncertainty or null reason.
- Use one empirical polar; document sample support and evaluation. No physics VPP or unsupported spatial wind field.
- Separate UI, analytical computation and versioned data contracts.
- Record run inputs, configuration, code revision and output hashes.

## Delivery gate
Validate one complete race before expanding. Initial case: Hayling 2026 Race 1, USA 9252; test whether leg 4 loss approaches one minute, without assuming the answer. Verify cohorts, gate, legs, maneuvers, rounding and loss reconciliation against actual data. Preserve human-readable event and observation examples. No unverified result counts as acceptance.

## Exclusions
No required video, inferred sailor intent, or mandatory instrument telemetry. Hayling VPP supplies data and candidate methods, not the new application's architecture.

## R02 — Benchmark populations (mandatory)
- R02.1: Primary subject for initial validation: USA 9252, Hayling 2026 Race 1.
- R02.2: Primary reference population: the boats ranked 1 through configured N (default 15) in the published overall regatta standings, not the 15 fastest GPS tracks, nearest boats, or leaders at a mark.
- R02.3: Secondary reference population: boats selected by published finishing rank for the analyzed race. Population size is independently configurable, default 15.
- R02.4: Individual reference: a distinct user-selected boat in published results; disclose unavailable track and leave comparison unsupported. Subject is configurable (initial default USA 9252).
- R02.5: Keep overall and race-specific populations distinct. Show reference population and contributing boat IDs on every comparative metric.
- R02.6: Preserve published rank, sail number, results source, and track availability. Missing tracks SHALL NOT cause automatic replacement with lower-ranked boats.
- R02.7: Exclude the subject from its own comparison statistic if it belongs to the cohort; preserve official cohort membership and disclose effective sample size.
- R02.8: Compare like legs, comparable course progress and supported conditions; disclose exclusions, aggregation method and sample count. Do not compare unsupported intervals.
- R02.9: Apply the reference populations to leg performance, speed/pointing, maneuver phases, roundings and progress losses where data supports comparison.
- R02.10: Acceptance: reconcile configured overall membership and ranks against the published standings; independently reconcile race-specific membership against published race results. Source certification and actual event support are separate validation gates.


## Integrity and uncertainty refinements — 2026-12-23
- D01: For repeated valid observations at the same UTC, retain earliest source ordinal. If valid coordinates conflict, mark retained fix ambiguous, reject extra rows, and keep adjacent distance and speed null with reason; identical-position duplicates retain deterministic lineage. Chronological sorting shall not bridge nonadjacent records or time gaps. Timestamp order diagnostics and gap reasons shall be inspectable. See validation/race1-9252.md for T02–T04 evidence.
- R03.1: Every comparable-progress observation must identify progress definition (signed projection toward wind axis vs distance or projection to target), reference boat/cohort, measurement support, direct vs estimated status, and null reason. Distinguish rough mark-offset comparison from fully supported matching; do not render estimated values indistinguishably from directly supported ones. No unsupported extrapolation across gaps.
- R04.1: Test inference separately on clean upwind/downwind support, reaches, light/variable wind and unclear maneuvers. Expose wind source, support, confidence, correction and abstention. Wind-dependent metrics or speed-bin targets stay unavailable when prerequisite wind data is absent or ambiguous; GPS-only ground metrics remain available (R09).
- R03/R04 acceptance additions: synthetic unsupported comparable progress yields a visible gap or labelled estimate where an explicitly validated method permits it; contradictory fleet angles in light or reaching conditions must yield an abstention or visibly low confidence. Quantitative tolerance remains TBD pending validation. Source rationale: competitive-evidence-2.md. This supplements, not closes, T01.


## T06 source and cohort contract refinements
- D02: Manifest source must expose sail, exact expected compressed filename, SHA-256 of decompressed bytes, count and status. Verify file and content hashes, manifest counts, event/race document identity and KML folder identity before applying quality inspection. Missing, verified empty, nonempty, integrity error and no-valid-fixes states are distinct. Do not assign zero performance to missing or unsupported tracks.
- R02.11: Match score and tracker sail identities exactly; an explicit, one-to-one reviewed alias is permitted only with identity evidence. Do not silently match numeric sail alone or silently add an unranked tracker to a ranked cohort. Preserve published score literally and treat discarded numeric scores as race results, coded nonfinishes/penalties as non-rank scores; tie or ambiguous rank data must be reviewed rather than guessed.
- R02.12: Record results source, version/status, immutable hashes of normalized results/reference inputs and inventory, both cohort-size statuses, effective config and input/resolved configuration hashes. Independently parameterized overall and race-finish membership are distinct. Preserve official member with unavailable data, exclude subject from its own comparison statistic, retain candidate-vs-actual support distinction, and report effective sample size per comparison. Owner delegated selection: default top 15 for each cohort, independently configurable. Historical provisional candidate CSVs remain historical; the organizer scoring source remains provisional regardless of configuration approval. Positive integer sizes must not exceed available published ranked membership. See `config/analysis-defaults.json` and `coach/config.py`. See [T06 source evidence](../../../plan/validation/race1-fleet.md).


## T08 synchronized GPS replay contract (R01, R09)
- A single UTC microsecond cursor and selected interval set the position, speed display and evidence together. Reviewed events shall call the same interval-selection contract; pre-event replay must not fabricate an event or course designation.
- Exact valid fixes are observed; within supported edges, interpolated positions are estimates. Gaps, ambiguous fixes, and outside-track intervals remain unsupported. Ground speed is the normalized edge-average over a half-open interval; no fabricated water speed, instantaneous speed or extrapolation. Clipping preserves the original edge source and ordinals.
- The private generator verifies source and inventory/cohort hashes, respects exact reviewed identity reconciliation, includes missing selections and uses configurable subject/peer selection and playback rate. Generated track-bearing HTML stays private, outside docs/. See [T08 implementation and validation](../../../plan/validation/replay.md).


## T09 moving gate and observed limit-passage contract (R06)
- Time-matched guard and limit tracks drive the proposed gate. The guard track is a separately identified viewer endpoint, not inferred from rabbit trajectory; match the rabbit independently. The primary geometric opening is a supported close passage of the observed limit track with outward motion; preserve the unofficial viewer start independently. The actual legal mark/guard roles, official signal, gate closure and committee appointment must be reviewed. A viewer timestamp outside tracking range must fail explicitly; any track-only recovery is separate and cannot silently replace it.
- Configurable role mappings, gap limits, passage windows, proximity/departure and slow/return thresholds are retained with input hashes. Solve moving finite-line crossings between jointly supported observations with approach/departure signs and ground-course proxies; store source IDs and original ordinals for boat, guard and limit. Unavailable/ambiguous crossings stay unresolved, never infer OCS or DNS. The same passage regression must run on all ten races. See [T09 evidence](../../../plan/validation/gate-regression.md).


- R04.2: Wind sources beyond the five Solent stations are being looked into (T37). Each added source SHALL be labelled measured, modelled or estimated from the fleet, and tested against the stations before any answer uses it. See [wind source search](../../../plan/validation/wind-source-search.md). Added 2026-12-25 at the owner's request.


## R11 - Sailing analysis measures (mandatory)

Added 2026-12-24 from the owner's direction and the [analysis gap review](analysis-gap-review.md). Items marked **owner priority** come first.

Common rules for every R11 measure:
- Report per leg and for the race, for the subject, the overall top 15 and the race top 15, naming contributing boats and sample size (R02).
- Link every value to its source fixes, method version and configuration. Never bridge gaps; report unsupported time as unknown instead of dropping it.
- Port and starboard are inferred from which of the fleet's two courses a boat is on. Where a leg has no two clear sides, the tack is unknown.
- Use ground speed and ground track. Do not describe a result as speed through the water, heading or measured wind.

| ID | SHALL | Task |
|---|---|---|
| R11.1 | Report time and distance on port, on starboard, in maneuvers and unknown. The parts sum to the leg total | T21 |
| R11.2 | Report straight-line speed, angle and progress separately for port and starboard, upwind and downwind, with maneuvers excluded, and show any difference between tacks | T22 |
| R11.3 | Report metres and seconds lost per maneuver against a declared benchmark, with entry, minimum and exit speed and turn rate, and compare port-to-starboard with starboard-to-port turns. Losses here SHALL NOT be counted again in R03 | T23 |
| R11.4 | Report distance sailed against leg length and cohort | T24 |
| R11.5 | Report rank at each mark and places gained or lost on each leg | T25 |
| R11.6 | Report start performance: time after the gate opened, position along the gate, speed at crossing, and gap to the leader at the start and after 30, 60 and 120 s | T26 |
| R11.7 | **Owner priority.** Report headers and lifts: when each shift reached the boat, share of time on the lifted tack, and how long the boat stayed on a header. For every tack, colour the track and say in plain words how long we think the boat was on a header, with wind arrows on the track; word it as an estimate. Requires a supported shift estimate (R04); otherwise unknown | T27, T11c |
| R11.8 | **Owner priority.** Report how many times the boat overstood, for how long, and the extra metres and seconds sailed. Short overstands are not important: those below a configurable threshold SHALL be left out of the count and findings but kept in the evidence. State layline uncertainty, and distinguish a late shift from overstanding where supported | T28 |
| R11.9 | **Owner priority.** Analyse the top of the cone, the last 300-400 m to the windward mark (configurable): whether the boat entered from the left or the right, looking upwind, and its time, distance, tacks, overstand and places gained or lost from there to the mark, compared with the cohort and with boats entering from the other side | T34 |
| R11.10 | Report time and distance left and right of the rhumb line, looking upwind on beats | T29 |
| R11.11 | Compare two chosen boats, splitting the gain into forward, sideways and toward-the-mark parts | T30 |
| R11.12 | Report best speed sustained over set durations, none shorter than fix spacing supports | T31 |
| R11.13 | Apply one shared filter for leg type, tack and maneuvers to every results view | T32 |
| R11.14 | Combine the same measures across races without mixing cohorts or hiding missing races | T33 |

Open parameters, not to be assumed silently:
- The threshold for a short overstand (R11.8). TBD by the owner.
- The top-of-cone distance (R11.9). Proposed: report both 300 m and 400 m until the owner picks one.
- "Last 300-400 m" is read as the approach to each windward mark. To be confirmed by the owner.
