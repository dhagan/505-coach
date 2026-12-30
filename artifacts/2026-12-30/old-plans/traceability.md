# Where each requirement stands

Checked on 27 December 2026 at `5bd8b1f`, against the code, the tests and the ten built Hayling races. The earlier matrix, with its tolerances and contradictions, is in the project history (`git show 5bd8b1f:plan/traceability.md`).

| Word | Meaning |
|---|---|
| Built | Code, a test, and real output |
| Part | One of those is missing, or some of the requirement is |
| Not built | No code |
| Dropped | The owner said no, or a later requirement replaced it |

**Nothing here is accepted by the owner,** except the leg boundaries (T10a, 24 December). Tests are in `tests/`, named after the code: `legs.py` is tested by `test_legs.py`, unless another is named.

## The debrief questions

[Requirements](../../../plan/requirements.md). All 49 are built. The rules are in `coach/debrief_rules/`; the measuring code for each is in the [specification](../../../plan/specification.md).

| Questions | Rules | Tests | Ten races |
|---|---|---|---|
| R1, R2, R3, R4, R5, R6, R7, R8, R9 | `result.py` | `test_debrief_result.py` | R2, R3 and R6 missing in Race 4 |
| L1, L2, L3, L4, L5, L6, L7 | `leaders.py` | `test_debrief_leaders.py` | L6 missing in Race 5 |
| C1, C2, C3, C4 | `conditions.py` | `test_debrief_conditions.py` | C2 answered in Races 5, 6 and 10 only. C3 never: no wind measured on the course |
| E1 to E15 | `errors.py` | `test_debrief_errors.py` | E1, E2 and E3 missing in Race 4, E4 in 4, 5, 8 and 10, E6 in 8, E11 in 5 |
| E16, E17 | `costs.py`, `advice.py` | `test_ledger.py`, `test_debrief_advice.py` | All answered |
| H1, H2, H3, H4, H5 | `habits.py` | `test_habits.py` | H3 never: needs more events |
| V1, V2, V3 | `vmg.py` | `test_debrief_vmg.py` | All answered |
| P1, P2, P3, P4 | `polars.py` | `test_targets.py`, `test_target_card.py` | All answered |

That is 450 answers out of 490. The other 40 say "not enough data". All ten races pass the check back to the GPS points (`evidence.py`).

## The short report

[N1 to N42](../../2026-12-27/REQUIREMENTS.md). 36 built, 5 part, 1 dropped.

| Requirements | State | Code and tests |
|---|---|---|
| N1, N2, N3, N4, N6, N7, N8, N9, N10, N11, N13, N14, N15, N16, N17, N19, N24, N26, N28, N29, N36, N38 | Built | `summary.py` |
| N20 | Built in the short report. The full debrief still uses the top 15 | `summary.py` |
| N21, N23, N25, N32, N34, N42 | Built | `chain.py`, `gains.py` (in `test_chain.py`), `index.py` |
| N30 | Built. 3 of 20 beats pass its check | `shiftcost.py` (in `test_index.py`) |
| N12, N27 | Built | `run.sh` (`test_run_script.py`), `settings.py` |
| N31 | Built | `runmap.py`, `status.py` |
| N33, N37 | Built. Four small maps a race, not one | `winners.py` |
| N35 | Built | `questions.py` |
| N40, N41 | Part: real pages and PDF, but no test of `trackview.py` | none |
| N18, N22 | Part: the nightly run is built, but the download has only met made-up data, and a new day's wind is added by hand | `run.sh`, `fetch.py` |
| N39 | Part: within an hour is not measured, because the download is not | none |
| N5 | Dropped: percentages gave way to turns (N23) | |

## Older requirements

From the [older specification](specification-archive.md).

| ID | State | Where, and what is missing |
|---|---|---|
| R01 Linked views | Built | `results.py`, `replay.py`; `test_results_model.js` and the browser checks |
| R02 Who we compare with | Part | See below |
| R03 Gaps by progress | Built | `ledger.py`, `gains.py`. What is not explained is shown as "rest" |
| R03.1 Say how progress is measured | Built | `places.py`, `straightline.py` |
| R04 Wind source and doubt | Part | `conditions.py`, `fleet_wind.py`, `windcheck.py`. No way to correct the wind by hand |
| R04.1 Say nothing when wind is unclear | Built | `tacks.py`, `windcheck.py` |
| R04.2 More wind sources | Part | [Searched](../../../plan/validation/wind-source-search.md), none in use |
| R05 Turns and roundings | Built | `maneuvers.py`, `turncost.py`, `roundings.py` |
| R06 Moving gate | Part | `gate.py`. Not checked against the official start rules |
| R07 Ranked findings | Part | Losses are ranked with evidence. Crew questions dropped by the owner |
| R08 Same-day | Part | Building is timed. The whole path from finish to report is not |
| R09 GPS only | Built | `race.py`. Without wind files it says what is missing |
| R10 Dashboard and tutorial | Built | `status.py`, `runmap.py`, `dashboard.py`, `tutorial.py` |
| R11 Sailing measures | Part | See below |

| ID | State | Where, and what is missing |
|---|---|---|
| R02.1, R02.2, R02.4, R02.5, R02.6, R02.7, R02.8, R02.9 | Built | `config.py`, `cohorts.py`, `debrief.py`, `straightline.py` |
| R02.3, R02.10 | Part | Published race results are stored for Race 1 only. Races 2 to 10 use the GPS finish order, and say so |
| R02.11 | Part | `cohorts.py`. Tied ranks have no test |
| R02.12 | Built | `cohorts.py`, `config.py`. The results are still marked provisional |
| R11.1 | Built | `tacks.py` |
| R11.2 | Built | `straightline.py` |
| R11.3 | Built | `turncost.py` |
| R11.4 | Built | `timesplit.py` |
| R11.5 | Built | `places.py` |
| R11.6 | Built | `start.py` |
| R11.7 | Built | `tacks.py`, `shifts.py`. Mostly cannot say, because the stations do not back the shifts |
| R11.8 | Built | `laylines.py` |
| R11.9 | Built | `topcone.py` |
| R11.10 | Built | `courseside.py`, `gybes.py` |
| R11.11 Two-boat comparison | Not built | The results page draws two boats, but does not split the gain. Set aside |
| R11.12 | Built | `heldspeed.py` |
| R11.13 One filter for every view | Not built | The questions page has filters, the results page does not. Set aside |
| R11.14 | Built | `habits.py` |

| Rule | State | Where |
|---|---|---|
| D01 Repeated times | Built | `ingest.py` |
| D02 Tracks match their list | Built | `fleet_inventory.py` |
| T08 Replay | Built | `replay.py` |
| T09 Gate opening and crossings | Part | `gate.py`. As R06 |
| Never measure across a GPS gap; hashes and point numbers kept | Built | `ingest.py`, `kml.py`, `legs.py`, `evidence.py` |
| One empirical polar | Built | `polar_curve.py`, `targets.py` |
| Delivery gate: one complete race accepted | Open | Waits for the owner (T42.02) |
