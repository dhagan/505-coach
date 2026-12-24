# Requirements traceability (T01a)

Checked 2026-12-24 at commit `9ad14b3` (`feature/t10a-leg-event-graph`), by reading the code and tests rather than copying earlier status claims. Requirements: [specification.md](specification.md). Tasks: [tasks.md](tasks.md).

**Summary:** no requirement R01–R10 is verified or accepted as a whole. R01, R02, R06 and R09 are partial. R03, R04, R05, R07, R08 and R10 are open. The only owner acceptance is of task T10a. T10b, T16a and T20a are in progress on other branches and are not counted here.

| Status | Meaning here |
|---|---|
| open | No code that meets the requirement; prerequisites may exist |
| partial | Some of the acceptance is met; the rest has no code or no evidence |
| implemented | Code covers the text, but part of it has no test |
| verified | Tests cover it, plus real-data evidence where the requirement concerns real data |
| accepted | Verified, and the owner accepted the requirement |

Tests are written `file: test_name`, where `gate` means [tests/test_gate.py](../tests/test_gate.py), and so on. `js` means a named case in [tests/test_replay_model.js](../tests/test_replay_model.js), run through `replay: test_javascript_replay_model`. "Browser check" is [tests/replay_browser_check.py](../tests/replay_browser_check.py); it runs only in its own CI workflow, not under `unittest discover`.

## 1. Requirements

### R01–R10

| ID | Task | Module | Tests | Evidence | Status and gap |
|---|---|---|---|---|---|
| R01 Linked views | T08, T20 | [replay.py](../coach/replay.py), [replay-model.js](../coach/web/replay-model.js), [replay-ui.js](../coach/web/replay-ui.js) | js: `window clipping excludes gaps and preserves synchronized times`; browser check | [replay.md](validation/replay.md), [JSON](validation/replay-validation.json) | **partial**: shared cursor and interval work. No event can be selected, which is the acceptance |
| R02 Cohorts | T06, T13, T20 | [cohorts.py](../coach/cohorts.py), [config.py](../coach/config.py) | See R02.1–R02.12 | [race1-fleet.md](validation/race1-fleet.md) | **partial**: membership verified; nothing is compared yet |
| R03 Progress gaps, VMC/VMG | T13 | none | none | none | **open**: T10a leg times are a prerequisite only |
| R04 Wind | T11 | [environment.py](../coach/environment.py) (inputs only) | See T11a–T11d | [environment inventory](validation/environment-source-inventory.md) | **open**: no inference, confidence, correction or abstention |
| R05 Maneuvers and roundings | T10b | [legs.py](../coach/legs.py) (boundaries only) | See T10a | [race1-legs.md](validation/race1-legs.md) | **open**: no tacks, gybes or phases on this branch |
| R06 Moving gate | T09 | [gate.py](../coach/gate.py), [course_context.py](../coach/course_context.py), [gate_regression.py](../coach/gate_regression.py) | See T09 contract | [gate-regression.md](validation/gate-regression.md) | **partial**: geometry only. Event sailing instructions not retrieved, so the "official rule" check cannot be done |
| R07 Findings and questions | T14 | none | none | none | **open** |
| R08 Upload-to-debrief time | T15 | none | none | none | **open**: no workflow to time; target TBD |
| R09 GPS-only | T08, T11, T20 | [ingest.py](../coach/ingest.py), [replay.py](../coach/replay.py), [legs.py](../coach/legs.py) | replay: `test_sources_and_missing`; legs: `test_whole_course_in_order` (GPS-only fixtures) | [replay.md](validation/replay.md), [race1-legs.md](validation/race1-legs.md) | **partial**: ground speed, distance and leg time need no other sensor. The rest of the workflow does not exist |
| R10 Dashboard and tutorial | T16 | none ([docs/index.html](../docs/index.html) is hand-written) | none | none | **open**: some artifacts carry schema and input hashes, but nothing collects them |

### R02 sub-requirements

| ID | Task | Module | Tests | Evidence | Status and gap |
|---|---|---|---|---|---|
| R02.1 Subject USA 9252 | T06 | [config.py](../coach/config.py) | config: `test_default_settings` | [cohort config](validation/cohort-config-validation.json) | **verified** |
| R02.2 Overall top N | T06 | [cohorts.py](../coach/cohorts.py) | cohorts: `test_preserve_missing_members_and_exclude_subject`, `test_independently_configurable_memberships_and_reference` | [cohort CSV](validation/race1-cohort-candidate.csv) | **verified** against the provisional table |
| R02.3 Race top N | T06 | [cohorts.py](../coach/cohorts.py) | As R02.2; cohorts: `test_numeric_discard_is_finish_penalty_code_is_not` | [cohort CSV](validation/race1-cohort-candidate.csv) | **verified** against the provisional table |
| R02.4 Individual reference | T06, T20 | [cohorts.py](../coach/cohorts.py), [config.py](../coach/config.py) | cohorts: `test_independently_configurable_memberships_and_reference`; config: `test_config_file_and_invalid_values` | [cohort config](validation/cohort-config-validation.json) | **partial**: command line only. No test of a reference with no track; no comparison |
| R02.5 Keep populations distinct, name boats per metric | T06, T13 | [cohorts.py](../coach/cohorts.py) | config: `test_independent_overrides_and_provenance` | [race1-fleet.md](validation/race1-fleet.md) | **partial**: distinct, but no metric output lists its boats |
| R02.6 Preserve ranks, no replacement | T06 | [cohorts.py](../coach/cohorts.py) | cohorts: `test_preserve_missing_members_and_exclude_subject`, `test_csv_preserves_official_membership_and_subject_exclusion` | [cohort CSV](validation/race1-cohort-candidate.csv): GER 9260 kept, no track | **verified** |
| R02.7 Exclude subject, effective sample | T06, T13 | [cohorts.py](../coach/cohorts.py) | cohorts: `test_preserve_missing_members_and_exclude_subject` | [cohort config](validation/cohort-config-validation.json) | **partial**: exclusion verified; code does not output an effective sample size |
| R02.8 Like-for-like comparison | T13 | none | none | Leg table in [race1-legs.md](validation/race1-legs.md), not produced by committed code | **open** |
| R02.9 Apply cohorts to all metrics | T10b, T13 | none | none | none | **open** |
| R02.10 Reconcile with published results | T06 | [cohorts.py](../coach/cohorts.py) | cohorts: as R02.2 | [race1-fleet.md](validation/race1-fleet.md), [results CSV](../data/reference/hayling-2026-results.csv) | **verified** against the stored CSV; source still provisional |
| R02.11 Exact identity, reviewed aliases, ties | T06 | [cohorts.py](../coach/cohorts.py) | cohorts: `test_alias_cannot_override_exact_or_use_missing_track`, `test_numeric_discard_is_finish_penalty_code_is_not` | [aliases CSV](../data/reference/hayling-2026-race1-reviewed-aliases.csv) | **implemented**: no test for tied ranks or the alias-file checks |
| R02.12 Provenance and sizes | T06 | [cohorts.py](../coach/cohorts.py), [config.py](../coach/config.py) | config: `test_independent_overrides_and_provenance`; cohorts: `test_unsupported_ranks_and_cohort_size` | [cohort config](validation/cohort-config-validation.json) | **partial**: results provenance is built in the untested command-line block; no sample size per comparison |

### Refinements, contracts and integrity rules

| ID | Task | Module | Tests | Evidence | Status and gap |
|---|---|---|---|---|---|
| R03.1 Labelled comparable progress | T13 | none | none | none | **open** |
| R04.1 Wind by condition, abstention | T11c | none | none | none | **open** |
| D01 Duplicate timestamps | T04 | [ingest.py](../coach/ingest.py), [inspect_track.py](../coach/inspect_track.py) | ingest: `test_sort_duplicate_invalid_and_lineage`, `test_conflicting_duplicate_suppresses_motion_on_both_sides`; inspect_track: `test_repeated_out_of_order_block` | [race1-9252.md](validation/race1-9252.md) | **verified**; Race 1 has no conflicting duplicates, so that branch is synthetic only |
| D02 Manifest integrity | T06 | [fleet_inventory.py](../coach/fleet_inventory.py) | fleet_inventory: `test_verified_empty_missing_and_valid`, `test_integrity_errors_fail_closed`, `test_manifest_rejects_path_escape_and_duplicate` | [inventory CSV](validation/race1-fleet-inventory.csv) | **implemented**: `no_valid_fixes` state has no test |
| T08 contract: cursor, support, private output | T08 | [replay.py](../coach/replay.py), [replay-model.js](../coach/web/replay-model.js) | js: `exact fixes, interpolation and half-open speed edges`, `no gap or coverage extrapolation; ambiguous retained fix not shown`; replay: `test_bad_identity_and_lineage`, `test_no_ambiguous_supported_edge` | [replay.md](validation/replay.md) | **implemented**: hash-mismatch and private-path refusals have no test |
| T09 contract: opening | T09 | [gate.py](../coach/gate.py) | gate: `test_tracked_limit_passage_not_viewer_signal`, `test_conflicting_signal_date_abstains` | [ten-race JSON](validation/gate-ten-race-regression.json) | **implemented**: nine races plus a Race 6 recovery. `regress`, `recovery` and ambiguous passages have no test |
| T09 contract: crossings | T09 | [gate.py](../coach/gate.py) | gate: `test_moving_finite_segment_root`, `test_rotating_gate_nonlinear_root`, `test_dynamic_limit_relative_crossing`, `test_gap_no_bridge_and_source_lineage`, `test_exact_knot_and_touch_not_crossing`, `test_no_wrong_side_ground_proxy` | [Race 1 gate JSON](validation/race1-gate-validation.json) | **partial**: Race 1 only, unreviewed; multiple crossings have no test |
| T09 contract: pathfinder | T09 | [gate.py](../coach/gate.py) | gate: `test_unique_guard_match_and_coverage`, `test_first_race_no_prior_rank_and_repeat_exclusion`, `test_slow_phase_does_not_bridge_gap` | [Race 1 gate JSON](validation/race1-gate-validation.json) | **partial**: AUS 9278 is a candidate, not a confirmed nomination |
| Source hashes and ordinals | T03 | [kml.py](../coach/kml.py), [ingest.py](../coach/ingest.py) | kml: `test_gzip_and_lineage`; ingest: `test_sort_duplicate_invalid_and_lineage` | [race1-9252.md](validation/race1-9252.md) | **verified** |
| UTC, coordinates, rejects | T04 | [ingest.py](../coach/ingest.py) | ingest: `test_timezone`, `test_rejected_intermediate`; inspect_track: `test_conflicting_duplicate_and_bad_timestamp_reported` | [race1-9252.md](validation/race1-9252.md) | **verified** |
| No motion across gaps | T04, T08–T10 | [ingest.py](../coach/ingest.py), [gate.py](../coach/gate.py), [legs.py](../coach/legs.py) | ingest: `test_gap`; gate: `test_gap_no_bridge_and_source_lineage`; legs: `test_sailed_excludes_gaps`, `test_gap_at_mark_reported_and_not_bridged` | [race1-fleet.md](validation/race1-fleet.md) | **verified**; gap limits differ by module (C8) |
| Source, method, units and uncertainty on every event and metric | T10, T13 | [legs.py](../coach/legs.py), [gate.py](../coach/gate.py) | legs: `test_closest_point_is_analytic_and_keeps_lineage` | [race1-legs.md](validation/race1-legs.md) | **partial**: events carry sources and a time bracket; no numeric uncertainty or confidence on legs |
| One empirical polar | T12a | none | none | none | **open**; has no R number |
| UI, analysis and data contracts separate | T08, T20 | [replay.py](../coach/replay.py) | replay: `test_safe_html_embedding` | none | **partial**: replay reads a versioned payload. Gate, legs and replay all load data through `storage_benchmark.py` |
| Run manifest: inputs, config, code revision, outputs | T16a | [config.py](../coach/config.py), [legs.py](../coach/legs.py), [gate.py](../coach/gate.py) | config: `test_independent_overrides_and_provenance` | Hashes in the validation JSON files | **partial**: no module records code revision or its own output hash |
| Delivery gate: one complete race | T19 | none | none | none | **open** |

### Environment, UI and delivery subtasks

| Item | Module | Tests | Evidence | Status and gap |
|---|---|---|---|---|
| T10a Legs and event graph (R05, R03 input) | [legs.py](../coach/legs.py), [split_check.py](../coach/split_check.py) | legs: `test_whole_course_in_order`, `test_missed_mark_does_not_take_a_later_lap`, `test_close_rounding_that_never_reaches_line`, `test_retired_boat_crossing_finish_is_isolated`, `test_cumulative_comparison` | [race1-legs.md](validation/race1-legs.md), [split check](validation/race1-legs-split-check.json) | **accepted** (task). `graph()` and `full_course()` have no unit test |
| T10b Maneuver phases (R05) | none | none | none | **open**; in progress elsewhere |
| T11a Source inventory (R04) | [source manifest](../config/hayling-environment-sources.json) | environment: `test_bad_hash_rejected`, `test_station_unverified_location_not_invented` | [environment inventory](validation/environment-source-inventory.md) | **partial**: Emsmet position, station clock offset and NetCDF decoding unconfirmed |
| T11b Conventions and missing inputs | [environment.py](../coach/environment.py), [environment_batch.py](../coach/environment_batch.py) | environment: `test_current_direction_to_and_original_lineage`, `test_wind_direction_from_and_local_date`, `test_wrong_convention_rejected`, `test_non_utc_current_rejected`, `test_no_fill_or_overnight_current_interpolation`, `test_batch_validation_before_output` | [environment inventory](validation/environment-source-inventory.md) | **verified** |
| T11b Alignment and coverage | none | none | none | **open** |
| T11c Fleet wind graph | none | none | none | **open** |
| T11d Current sensitivity | none | none | none | **open** |
| T15a Timing (R08) | none | none | none | **open** |
| T16a Generated dashboard (R10) | none | none | none | **open**; in progress elsewhere |
| T16b Runnable tutorial (R10) | none | none | none | **open**; prose steps only |
| T17a Competitor matrix | none | none | [competitive-review.md](competitive-review.md) | **open**: vendor claims, no controlled test |
| T19a Release acceptance | none | none | none | **open** |
| T20a Navigation, shared selection, unavailable states | none | none | none | **open**; in progress elsewhere |
| T20b Race, boat and reference selector | [replay.py](../coach/replay.py) | replay: `test_sources_and_missing` | [replay.md](validation/replay.md) | **partial**: boats chosen at build time, then shown or hidden |
| T20b Synchronized track, time, evidence | [replay-ui.js](../coach/web/replay-ui.js) | Browser check | [JSON](validation/replay-validation.json) | **partial**: no events; browser run on synthetic data only |
| T20b Standings and splits | none | none | none | **open** |
| T20b Gap plots (seconds, metres, boat lengths) | none | none | none | **open** |
| T20b Maneuver and rounding comparison | none | none | none | **open** |
| T20b Gate view | none | none | none | **open** |
| T20b Wind/current provenance and polar views | none | none | none | **open** |
| T20b Browser and missing-state tests | [replay-ui.js](../coach/web/replay-ui.js) | Browser check; replay: `test_sources_and_missing` | [JSON](validation/replay-validation.json) | **partial**: replay only |
| T20c Findings drill-down (R07) | none | none | none | **open** |

### Prototype acceptance rows

From [prototype-acceptance.md](prototype-acceptance.md).

| Row | Covered by | Status |
|---|---|---|
| Ingestion | D01, UTC rule | **verified** |
| Gaps | Gap rule | **verified** |
| Cohorts | R02.6 | **verified** |
| Gate | T09 contract | **partial**: ambiguous case has no test |
| Maneuver, Loss accounting, Wind, UI | R05, R03, R04, R01 | **open** |
| Reproducibility | Byte-identical repeat runs of T10a ([work log](work-log.md)) and T11b ([environment inventory](validation/environment-source-inventory.md)) | **partial**: manual, no automated test |

## 2. Requirements with no test

**No code and no test:** R03, R03.1, R04 (inference), R04.1, R05 (maneuvers and phases), R07, R08, R10, R02.8, R02.9, one empirical polar, delivery gate, T11b alignment, T11c, T11d, T15a, T16a, T16b, T17a, T19a, T20a, T20c, and the T20b standings, gap, maneuver, gate, wind and polar views.

**Code exists, but this behaviour has no test:**

| Behaviour | Where | Affects |
|---|---|---|
| Event graph assembly: node and edge links, leg status, elapsed time | `graph()`, `full_course()` in [legs.py](../coach/legs.py) | R05, T10a |
| Full gate analysis: scenarios, pathfinder exclusion | `analyze()` in [gate.py](../coach/gate.py) | R06 |
| Ambiguous passage and multiple crossings | `limit_passage()`, `crossings()` in [gate.py](../coach/gate.py) | R06 |
| Ten-race regression and Race 6 recovery | [gate_regression.py](../coach/gate_regression.py) | R06 |
| Tied or incomplete ranks; alias-file validation | `read_results()`, `read_aliases()` in [cohorts.py](../coach/cohorts.py) | R02.11 |
| Results provenance block | command-line block in [cohorts.py](../coach/cohorts.py) | R02.12 |
| Individual reference with no usable track | `reconcile()` in [cohorts.py](../coach/cohorts.py) | R02.4 |
| Verified loading: source hash and count checks | `load_observations()` in [storage_benchmark.py](../coach/storage_benchmark.py) | All real-data stages |
| Refusal to write under `docs/`; input hash mismatch | [replay.py](../coach/replay.py), [gate.py](../coach/gate.py), [legs.py](../coach/legs.py) | Privacy, T08 |

## 3. Contradictions

| # | Conflict | Proposed resolution |
|---|---|---|
| C1 | **Race cohort size.** "Unresolved" in `AGENTS.md` (Domain rules) and the older part of `handoff.md`; "propose 15 pending review" in `architecture-draft.md` and `docs/decisions.html`; default 15, configurable, in `specification.md`, `config/analysis-defaults.json` and the T06 records | 15 is current: the owner delegated the choice. Correct `AGENTS.md` first, since agents read it as instruction |
| C2 | **Top 10 or top 15.** `work-log.md` says the original discussion mentioned top ten per race and asks to reconcile it. No answer is recorded | Owner to confirm 15. On stored results, 10 gives 10 race peers and 15 gives 14 |
| C3 | **Overall cohort.** "Fixed" top 15 in `architecture-draft.md` and `race1-fleet.md`; configurable in `specification.md` | Configurable, default 15 |
| C4 | **Branch policy.** `AGENTS.md` opens with "Work directly on main" and ends by superseding it. `handoff.md` ("main branch only") and `architecture-review.md` ("Main and Wiki") keep the old rule | Feature branches with validated merges. Delete the opening line in `AGENTS.md` |
| C5 | **T10a review.** Exit evidence asks for "reviewed legs". The owner accepted it, but `race1-legs.md` records no manual fleet review and graphs always say `unreviewed` | Keep the task accepted; treat boundaries as unreviewed candidates in T10b and T13 |
| C6 | **R09.** `handoff.md` and `work-log.md` say verified for the current slice; this file says partial | Same facts, stricter scope: the requirement covers the whole workflow |
| C7 | **R10.** `handoff.md` and `work-log.md` say partial; this file says open | A hand-written page and prose tutorial do not meet the acceptance |
| C8 | **"Supported" differs by module.** Ingestion and replay allow 30 s between fixes; gate and legs allow 10 s for boats and 6 s for marks | See tolerance N4 |
| C9 | **Polar ownership.** T12 cites R02, but R02 does not mention a polar and no R number does. Cohort work in T12 was done in T06 | Give the polar its own requirement ID |
| C10 | **"Official" or provisional results.** `AGENTS.md` and `architecture-draft.md` say official; the only source located is marked provisional | Say "published (provisional)" until a final table is found |
| C11 | **Stale status text.** "No tests executed yet" and "No performance results yet" in `architecture-draft.md`; "No tests or implementation yet" in `architecture-review.md`; 20 and 24 tests in `docs/index.html`; "CI not run for this branch" in `work-log.md` | Current: 70 tests pass. [CI run 51652030710](https://github.com/dhagan/505-coach/actions/runs/51652030710) ran all 70 with none skipped |
| C12 | **Hash provenance.** Config hashes use raw file bytes, so a Windows checkout with converted line endings gives another hash for the same settings. The local T10a graph records `997224f7…` for the gate config; the committed gate evidence has `fe34e4ab…`. Its inventory hash (`1ba916a2…`) also differs from the committed `8b193ac6…`; cause not established | Hash canonical JSON, or pin line endings with `.gitattributes`. Explain the inventory difference before T16a relies on hashes |

## 4. Numeric tolerances

Every suggested value is a **proposal for the owner**, not a decision.

### Not set anywhere

| # | Tolerance | Needed by | Proposal and evidence |
|---|---|---|---|
| N1 | Upload-to-debrief target | R08 | None: no baseline measured |
| N2 | Segment losses against leg delta | R03 | None: no segment method yet. Leg times alone already sum exactly (USA 9252 residual 0.0 s) |
| N3 | Gate crossing "within sampling tolerance" | R06 | **Proposal: the crossing's own sampling bracket, at most 4 s.** Opening brackets are 1–3 s in nine races; Race 1 leg boundary brackets have median 2 s, maximum 4 s |
| N4 | One boat-gap limit for "supported" | Integrity rules | **Proposal: 10 s everywhere.** Of 155,544 edges supported at 30 s, only 2 exceed 10 s; the 99.9th percentile is 4 s |
| N5 | Minimum supported share of a leg | R02.8 | **Proposal: flag below 95%.** 475 of 485 resolved Race 1 legs pass; the lowest is 81.5% |
| N6 | Smallest leg-time difference worth reporting | R03, R07 | None. Caution: boundaries differ from viewer splits by up to 6.2 s at the 95th percentile (Gate 3), so differences of a few seconds are weak |
| N7 | View synchronization | R01 | **Proposal: exact, 0 µs.** The replay already uses one integer-microsecond cursor and the browser check asserts equality |
| N8 | Repeat-run difference | R10 | **Proposal: none allowed, byte-identical excluding runtime metadata.** Already met by T10a and T11b |
| N9 | Station wind time alignment | R04, T11b | **Proposal: nearest report within 2.5 min**, half the 5-minute cadence. Says nothing about spatial validity |
| N10 | Model current time alignment | T11d | **Proposal: nearest sample within 7.5 min**, half the 15-minute cadence. Spatial limit: none |
| N11 | Boat length | R03 | None: no repository source. Cite the class rules |
| N12 | Comparable-progress matching and mark-offset limits | R03.1 | None |
| N13 | Minimum peers per comparison | R02.8 | None: Race 1 offers 12–14 per leg, but that does not show how many are enough |
| N14 | Wind confidence, angle spread and abstention limits | R04.1 | None |
| N15 | Tack, gybe, entry and recovery thresholds | R05 | None here; T10b in progress |
| N16 | Polar bins, minimum samples, quantiles, holdout error | T12a | None |
| N17 | Finding rank and confidence cut-offs | R07 | None |

### Set in code, not yet confirmed by the owner

| # | Setting | Value | Evidence and proposal |
|---|---|---|---|
| S1 | Split-check review flag ([split_check.py](../coach/split_check.py)) | 10 s | 490 of 492 comparisons are within it. **Proposal: keep as a review flag**, not an accuracy claim |
| S2 | Guard/limit passage distance ([gate-defaults.json](../config/gate-defaults.json)) | 20 m | Ten races span 0.66–7.44 m, including the Race 6 recovery. **Proposal: keep** |
| S3 | Pathfinder match ([gate-defaults.json](../config/gate-defaults.json)) | 20 m, 80% near, 90% coverage | Race 1 only: candidate median 7.3 m, runner-up 201.9 m. Test other races first |
| S4 | Leg thresholds ([legs-defaults.json](../config/legs-defaults.json)) | 60 m, 60 s, 15 m, 15 m, 0.5 m/s | Chosen on Race 1. Test on Races 2–10 first |
| S5 | Other gate thresholds: departure, slow and return phases, endpoint margin | See [gate-defaults.json](../config/gate-defaults.json) | No sensitivity study except opening offset |

## 5. What was checked

- Local: 70 tests, OK, 1 skipped (PyArrow); 4 of 4 JavaScript cases. The browser check was not rerun.
- Cohort figures recomputed from the committed CSVs with `coach.cohorts`: 87 exact and 3 alias matches; 14 overall and 14 race peers at size 15.
- Committed CSV and config hashes match the hashes in the evidence, using Git's bytes.
- N2–N5 used private Race 1 data, read-only and as aggregates. The graph's hash matches the committed split check.
- Not checked: the published results site, private environmental inputs, original course files for Races 2–10, or CI runs older than the current branch.

## R11 - added 2026-12-24, after this matrix was checked

R11.1 to R11.14 are all **open**: no implementing module, no test and no evidence yet. T10a and T10b supply their inputs. Owning tasks are listed beside each item in [specification.md](specification.md).
