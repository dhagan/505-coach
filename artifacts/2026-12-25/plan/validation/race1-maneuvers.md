# T10b - Race 1 maneuver and rounding phases

Private engineering evidence. Status: **implemented; manual review pending**. Nobody has reviewed these maneuvers by hand. Every record is a candidate from course over ground, and the output says `unreviewed`.

## Method

`coach/maneuvers.py`, thresholds in `config/maneuvers-defaults.json`. Input is the T10a event graph plus the same hash-checked tracks; a different inventory, gate configuration or track is rejected.

1. **Course.** Direction between consecutive original fixes (normally 3 s apart), on supported edges only. A gap ends the run. Up to 6 s below 0.5 m/s, as in a stalled tack, stays in the run; longer ends it.
2. **Turn.** Course changing at 3 deg/s or faster over 9 s, by at least 40 deg between the median courses before and after. Near a mark, 1.5 deg/s and 20 deg are enough. Slow bear-aways and brief wiggles are not maneuvers.
3. **Tack or gybe.** Allowed only if all of these hold; otherwise the turn is `unclassified_turn` with a reason:
   - the fleet's courses on the leg form two sides, with the direction to the next mark between them;
   - another two-sided leg points the opposite way;
   - where the two differ in ground speed by at least 1.25 times, the slower group is the beat, and it includes leg 1 where leg 1 is two-sided;
   - where they do not, leg 1 must be two-sided, and its group is the beat, because a gate start is sailed upwind (added 2026-12-24, [evidence](all-races.md); `label_basis` says which test decided);
   - the turn passes through the middle of the two sides by at least 15 deg each way.
4. **Rounding.** All turns within 15 s of a mark passage. Marks passed within 30 s of each other (Mark 1 and 1A) are one rounding. `composite` means several marks, or a tack or gybe inside the rounding; `components` lists each turn. A tack or gybe inside a rounding is not also listed separately.
5. **Phases.** Half-open intervals between original fixes, each with its ordinals:
   - entry: up to 12 s before the turn;
   - execution: from leaving the old course to settling on the new one (10% of the change), plus an adjoining speed dip;
   - recovery: until ground speed over the next three edges reaches 95% of the boat's own median on that leg and course, at most 45 s. `ended_by` says what stopped it.
6. A turn interrupted by a gap is `unresolved`, with no phases. Time between two close maneuvers is divided, never shared.

The beat/run step is an inference from fleet geometry and speed. It does not measure wind, and the maneuver output contains no wind direction.

## Fleet reference

| Leg | Boats | Two sides (deg) | Middle (deg) | Median speed (m/s) | Label |
|---|---:|---|---:|---:|---|
| 1 | 81 | 152 / 255 | 204 | 3.3 | tack |
| 2 | 83 | one course | - | 5.3 | none |
| 3 | 80 | 348 / 63 | 26 | 6.2 | gybe |
| 4 | 81 | 151 / 256 | 204 | 3.5 | tack |
| 5 | 80 | 347 / 62 | 25 | 6.4 | gybe |
| 6 | 80 | one course | - | 5.3 | none |

## Counts

| Type | Count | Median execution (s) | Median recovery (s) |
|---|---:|---:|---:|
| Tack | 741 (leg 1: 377, leg 4: 364) | 6 | 6 |
| Gybe | 204 (leg 3: 111, leg 5: 93) | 12 | 6 |
| Mark rounding | 319 (138 composite) | 15 | 12 |
| Unclassified turn | 78 | 12 | 9 |
| Unresolved turn | 14 | - | - |
| Unresolved rounding | 4 | - | - |

Roundings also contain 31 tacks and 61 gybes. The four unresolved roundings are FRA 9031, GBR 8749, GBR 8964 and RSA 9071 at Mark 1/1A, all for lack of continuous supported course.

Coverage: all six legs for 74 of 91 boats. Eleven boats have some legs skipped and six have none, because T10a left boundaries unresolved.

Unclassified reasons: pointing away from the next mark 23, stayed on one side 16, turns with no steady course between them 16, too close to the middle 12, long way round 6, near-full circle 5.

## Checks

- Tests: 94 run, OK, 1 skipped (PyArrow absent); 18 are for the detector and 6 for the review page. They cover a known tack, gybe and rounding, a gap inside a tack, in recovery and at a mark, and a slow bear-away.
- Two runs byte-identical (SHA-256 `c5a55f12...`), about 6 s each on the development PC.
- Real output: phases ordered and nonoverlapping, no phase crosses an unsupported edge, and every rounding between resolved legs is accounted for once.
- Side-switch count: a separate one-off script (not committed) counted when each boat changed fleet side for 12 s or more. It uses the same tracks and fleet sides, so it tests completeness, not truth:

| | Switches | Detected as such | In a rounding | Unclassified or unresolved | Missed |
|---|---:|---:|---:|---:|---:|
| Beats | 766 | 716 | 16 | 33 | 1 |
| Runs | 244 | 204 | 9 | 20 | 11 |

Another 25 tacks had no matching switch, mostly because the boat held a side for less than 12 s.

Sensitivity, changing one threshold at a time (turn rate 2-4 deg/s, minimum turn 30-50 deg, steady window 9-18 s, minimum side 10-20 deg, mark window 10-20 s): tacks 737-752, gybes 192-213. USA 9252 stayed at 12 tacks, 4 gybes and 4 roundings throughout.

## USA 9252

All six legs analysed; nothing unclassified or unresolved. Times are the start of execution, UTC.

| Leg | Type | Start | Course change (deg) | Execution (s) | Recovery (s) | Execution ordinals |
|---|---|---|---:|---:|---:|---|
| 1 | tack | 12:22:04 | +96 | 6 | 3 | 310-312 |
| 1 | tack | 12:24:52 | -102 | 9 | 3 | 366-369 |
| 1 | tack | 12:26:21 | +102 | 6 | 6 | 396-398 |
| 1 | tack | 12:30:46 | -95 | 6 | 3 | 512-514 |
| 1 | tack | 12:31:03 | +96 | 9 | 6 | 518-521 |
| 1-3 | rounding, Mark 1 + 1A (tack, then bear-away) | 12:31:57 | -191 | 27 | 15 | 536-545 |
| 3 | gybe | 12:34:01 | -79 | 9 | 3 | 577-580 |
| 3 | gybe | 12:37:13 | +88 | 15 | 3 | 641-646 |
| 3 | gybe | 12:39:40 | -84 | 9 | 36 | 690-693 |
| 3-4 | rounding, Gate 3 (gybe, round-up, tack) | 12:41:10 | +294 | 30 | 9 | 720-730 |
| 4 | tack | 12:46:12 | -102 | 7 | 8 | 821-823 |
| 4 | tack | 12:48:01 | +114 | 6 | 3 | 857-859 |
| 4 | tack | 12:51:03 | -107 | 4 | 21 | 918-919 |
| 4 | tack | 12:55:10 | +103 | 3 | 6 | 1000-1001 |
| 4 | tack | 12:58:45 | -105 | 3 | 27 | 1072-1073 |
| 4 | tack | 13:01:34 | +118 | 3 | 3 | 1128-1129 |
| 4 | tack | 13:02:19 | -111 | 3 | 6 | 1143-1144 |
| 4-5 | rounding, Change 2 | 13:03:25 | -99 | 6 | 9 | 1165-1167 |
| 5 | gybe | 13:09:01 | -78 | 9 | 15 | 1277-1280 |
| 5-6 | rounding, Mark 4 | 13:13:52 | -101 | 6 | 6 | 1374-1376 |

These durations are not losses, and no comparison with other boats has been made.

## Limitations

- With fixes 3 s apart, a tack spans one to three edges. Treat each phase boundary as uncertain by at least one fix interval; differences of 3-6 s between single tacks mean little.
- `speed regained` means ground speed near the boat's own median. It is not full recovery of pointing or VMG, and current affects it differently on each side.
- Gentle gybes through dead downwind, near 2 deg/s, are missed (the 11 above). Gybes ending within 15 deg of the middle are unclassified.
- One pair of fleet sides is used for a whole leg, so a large wind shift would blur it.
- The 15 s mark window is a convention: a tack just inside it joins the rounding, one just outside does not.
- Thresholds were chosen on Race 1 and not tried on Races 2-10.

## Owner must review by hand

`coach/maneuver_review.py` builds a private page for this: 51 records with track, speed, course and phases, plus verdict fields that start empty. It holds the 20 USA 9252 records, 19 doubtful cases from other boats (the first two of each reason) and the 12 side changes the detector missed. The map puts upwind at the top, using the middle of the fleet's tacking courses on legs 1 and 4 (about 204 deg). That is an estimate for display, labelled as such on the page, not a measured wind. The course chart and text give the angle of the track over the ground off that same estimate, with port or starboard tack. Verdicts are kept in the browser and downloaded as `maneuver-verdicts.json`, tied to the hash of the reviewed output. Nothing has been filled in yet.

1. USA 9252, all 20 rows above, against the replay: is each one real, is the label right, and are the phase limits sensible?
2. The Mark 1 + 1A and Gate 3 roundings: should a tack or gybe inside the rounding stay there, or be listed separately?
3. The recovery rule (95% of own median ground speed): is it useful for coaching, given that half of all tacks recover within 6 s?
4. A sample of other boats, including some unclassified turns and the missed gentle gybes (for example FRA 9221 at 12:40:56 and USA 8867 at 13:15:28).
5. The assumption that the slower opposed legs are beats.

T10b's exit evidence requires this review, so it stays open until then.

## Reproduce privately

```sh
python -m coach.maneuvers .private/legs.json .private/fleet_inventory.json <race1-fleet> .private/course-r1-original.json .private/maneuvers.json --explain "USA 9252"
python -m coach.maneuver_review .private/maneuvers.json .private/fleet_inventory.json <race1-fleet> .private/course-r1-original.json .private/maneuver-review.html --at "FRA 9221@12:40:56"
```
