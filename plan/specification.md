# 505 Coach — specification

Normative requirements. Design rationale and candidate methods: [architecture-draft.md](architecture-draft.md). Backlog: [tasks.md](tasks.md). SHALL denotes required behavior; TBD denotes unresolved parameters.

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
- R02.12: Record results source, version/status, immutable hashes of normalized results/reference inputs and inventory, both cohort-size statuses, effective config and input/resolved configuration hashes. Independently parameterized overall and race-finish membership are distinct. Preserve official member with unavailable data, exclude subject from its own comparison statistic, retain candidate-vs-actual support distinction, and report effective sample size per comparison. Owner delegated selection: default top 15 for each cohort, independently configurable. Historical provisional candidate CSVs remain historical; the organizer scoring source remains provisional regardless of configuration approval. Positive integer sizes must not exceed available published ranked membership. See `config/analysis-defaults.json` and `coach/config.py`. See [T06 source evidence](validation/race1-fleet.md).


## T08 synchronized GPS replay contract (R01, R09)
- A single UTC microsecond cursor and selected interval set the position, speed display and evidence together. Reviewed events shall call the same interval-selection contract; pre-event replay must not fabricate an event or course designation.
- Exact valid fixes are observed; within supported edges, interpolated positions are estimates. Gaps, ambiguous fixes, and outside-track intervals remain unsupported. Ground speed is the normalized edge-average over a half-open interval; no fabricated water speed, instantaneous speed or extrapolation. Clipping preserves the original edge source and ordinals.
- The private generator verifies source and inventory/cohort hashes, respects exact reviewed identity reconciliation, includes missing selections and uses configurable subject/peer selection and playback rate. Generated track-bearing HTML stays private, outside docs/. See [T08 implementation and validation](validation/replay.md).


## T09 moving gate and observed limit-passage contract (R06)
- Time-matched guard and limit tracks drive the proposed gate. The guard track is a separately identified viewer endpoint, not inferred from rabbit trajectory; match the rabbit independently. The primary geometric opening is a supported close passage of the observed limit track with outward motion; preserve the unofficial viewer start independently. The actual legal mark/guard roles, official signal, gate closure and committee appointment must be reviewed. A viewer timestamp outside tracking range must fail explicitly; any track-only recovery is separate and cannot silently replace it.
- Configurable role mappings, gap limits, passage windows, proximity/departure and slow/return thresholds are retained with input hashes. Solve moving finite-line crossings between jointly supported observations with approach/departure signs and ground-course proxies; store source IDs and original ordinals for boat, guard and limit. Unavailable/ambiguous crossings stay unresolved, never infer OCS or DNS. The same passage regression must run on all ten races. See [T09 evidence](validation/gate-regression.md).
