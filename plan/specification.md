# 505 Coach — specification

Normative requirements. Design rationale and candidate methods: [architecture-draft.md](architecture-draft.md). Backlog: [tasks.md](tasks.md). SHALL denotes required behavior; TBD denotes unresolved parameters.

| ID | SHALL | Acceptance |
|---|---|---|
| R01 | Synchronize map, time plots, event selection and evidence | Selecting an event selects identical time interval in all views |
| R02 | Compare against published overall top 15, published race cohort and selectable boat | Match official membership; disclose missing tracks; race cohort size TBD |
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
- R02.2: Primary reference population: the boats ranked 1 through 15 in the published final overall regatta standings, not the 15 fastest GPS tracks, nearest boats, or leaders at a mark.
- R02.3: Secondary reference population: boats selected by published finishing rank for the analyzed race. Population size TBD; do not silently assume 15.
- R02.4: Individual reference: any user-selected boat with available track data.
- R02.5: Keep overall and race-specific populations distinct. Show reference population and contributing boat IDs on every comparative metric.
- R02.6: Preserve official rank, sail number, results source, and track availability. Missing tracks SHALL NOT cause automatic replacement with lower-ranked boats.
- R02.7: Exclude the subject from its own comparison statistic if it belongs to the cohort; preserve official cohort membership and disclose effective sample size.
- R02.8: Compare like legs, comparable course progress and supported conditions; disclose exclusions, aggregation method and sample count. Do not compare unsupported intervals.
- R02.9: Apply the reference populations to leg performance, speed/pointing, maneuver phases, roundings and progress losses where data supports comparison.
- R02.10: Acceptance: reconcile the 15 named boats and ranks against official final standings; independently reconcile race-specific membership against published race results. Actual names and sail numbers remain unverified and must be populated before acceptance.
