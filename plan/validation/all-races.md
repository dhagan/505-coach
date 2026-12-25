# All ten Hayling 2026 races, built with one command

Status: run on real tracks on 2026-12-24, from commit `e491c3f`. Nothing here has been reviewed by hand. Everything is an estimate from GPS.

## Summary

- **Race 1 is unchanged.** All 17 stage outputs and the results page are byte-for-byte the same as before this work, on the same computer and checkout.
- **Nine of ten races build a results page.** Race 6 gives only a track replay, because its course file has the wrong start date.
- **Races 7, 8, 9 and 10 now have tack, gybe, layline and side analysis.** The boats sailed at much the same speed both ways there, so leg 1 is taken as upwind, as it is after a gate start. See "Upwind and downwind in light wind".
- **Wrong mark times are fixed.** The largest remaining gaps look like the viewer's mistakes. See "Wrong mark times".
- **USA 9252 has no start or leg 1 in Race 4.** Its track matches the guard boat's, so it looks like the boat that led the gate open. This is a hypothesis from GPS, not an official nomination.

## Race by stage

`yes` ran and has results. `part` ran, with some legs unknown. `none` ran, but could not tell anything. `FAIL` did not work. `-` was not possible after an earlier failure.

| Stage | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Fleet inventory | yes | yes | yes | yes | yes | yes | yes | yes | yes | yes |
| Boat groups | published | GPS | GPS | GPS | GPS | overall only | GPS | GPS | GPS | GPS |
| Track replay | yes | yes | yes | yes | yes | yes | yes | yes | yes | yes |
| Course window | yes | yes | yes | yes | yes | yes, empty | yes | yes | yes | yes |
| Gate geometry (own stage) | yes | yes | yes | yes | none | FAIL | none | yes | yes | yes |
| Legs | yes | yes | yes | yes | yes | FAIL | yes | yes | yes | yes |
| Split cross-check | yes | yes | yes | yes | yes | - | yes | yes | yes | yes |
| Mark roundings | yes | yes | yes | yes | yes | - | yes | yes | yes | yes |
| Tacks and gybes | yes | yes | yes | yes | part: not leg 3 | - | yes | yes | yes | yes |
| Headers and lifts | leg 4 | leg 4 | leg 4 | leg 1 | none | - | leg 1 | none | leg 3 | none |
| Straight-line speed | yes | yes | yes | yes | yes | - | yes | yes | yes | yes |
| Laylines | yes | yes | yes | yes | yes | - | yes | yes | yes | yes |
| Top of the beat | yes | yes | yes | yes | yes | - | yes | yes | yes | yes |
| Cost of tacks and gybes | yes | yes | yes | yes | part: not leg 3 | - | yes | yes | yes | yes |
| Gate start | yes | yes | yes | yes, not USA 9252 | yes | - | yes | yes | yes | yes |
| Side of the beat | yes | yes | yes | yes | yes | - | yes | yes | yes | yes |
| Places | yes | yes | yes | yes | yes | - | yes | yes | yes | yes |
| Answer to shifts | leg 4 | leg 4 | leg 4 | leg 1 | none | - | leg 1 | none | leg 3 | none |
| Wind and tide files | not run | not run | not run | not run | not run | not run | not run | not run | not run | not run |
| **Results page** | yes | yes | yes | yes | yes | **no** | yes | yes | yes | yes |
| Questions answered / partly / not ready | 6/18/1 | 6/18/1 | 7/17/1 | 4/13/8 | 6/15/4 | | 6/18/1 | 6/16/3 | 6/18/1 | 6/16/3 |

The wind and tide stage is not used by the page, so the command leaves it out.

### Why

- **Race 6.** The course file gives the start as 10 July 12:23 UTC, but the boats were tracked on 8 July from 14:17. The start is not repaired or guessed. A separate diagnostic found the gate opening at 14:23:02 on 8 July ([gate regression](gate-regression.md)); using it needs the owner's decision.
- **Gate geometry in races 5 and 7** says "guard phase unresolved", because that stage reads only 7 minutes after the start signal. The legs stage reads the whole race and did find the starts. Nothing uses the gate stage's own output.
- **Headers and lifts** need port and starboard boats to swing together. Where they did not, the answer stays unknown.

## Upwind and downwind in light wind

Until 2026-12-24 a leg counted as downwind only when the fleet sailed it at least 1.25 times faster than the legs the other way. In races 7 to 10 it did not. Where speeds are that close, leg 1 is now taken as upwind, because a gate start is sailed upwind. Speed still decides wherever it can.

Checks, none of which the method uses:

- **Races 1 to 5.** Speed decides, and leg 1 is upwind in all five. No label changed.
- **Recorded wind.** The angle between each leg's middle direction and the wind at five stations while the fleet sailed it. Zero is straight upwind:

| Race | Legs taken as beats, Bramblemet and Chimet | Legs taken as runs, Bramblemet and Chimet |
|---|---|---|
| 7 | 6 to 15 deg | 144 to 178 deg |
| 8 | 7 to 19 deg | 163 to 180 deg |
| 9 | 2 to 4 deg | 177 to 180 deg |
| 10 | 2 to 7 deg | 163 to 176 deg |

The other three stations also put every leg on the same side in races 7 and 8. In races 9 and 10 they were 28 to 86 deg off the beats and 92 to 178 deg off the runs, so they agree but some only just.

Not checked: whether thresholds set in Race 1's wind, such as those for laylines and turn costs, suit light wind. Gybes there turn through a smaller angle, so some may be missed.

## Checks against the race viewer

The viewer uses the same trackers, so this is a cross-check, not proof. "Same order" compares boats that both list as finishing.

| Race | Finishers, ours | Finishers, viewer | Same order | Same top 15 | Boats over 60 s apart at some mark | USA 9252 finish by GPS |
|---|---|---|---|---|---|---|
| 1 | 81 | 81 | yes | yes | 0 | published result used |
| 2 | 76 | 76 | two pairs swapped (23rd/24th, 28th/29th) | yes | 1 | 56 |
| 3 | 76 | 75 | yes | yes | 3 | 10 |
| 4 | 78 | 77 | yes | no: AUS 9278 missed, USA 9228 in | 0 | 20 |
| 5 | 85 | 83 | yes | yes | 2 | 5 |
| 7 | 85 | 82 | yes | yes | 0 | 23 |
| 8 | 85 | 76 | yes | no: RSA 8725 and USA 9228 in, AUS 9269 and USA 9284 out | 3 | 52 |
| 9 | 76 | 75 | yes | yes | 1 | 19 |
| 10 | 70 | 78 listed, 6 of them scored DNC or BFD | yes | yes | 2 | 31 |

Why the viewer leaves out boats that we see finishing, 11 of them in Race 8, is not known. A disqualification cannot be seen in GPS.

**Wrong mark times, found and fixed on 2026-12-24.** Three faults put some of our times on the wrong pass of a mark:

1. *First seconds of the race.* A boat passing the gate or a mark soon after the start was taken as rounding it. Now a pass is dropped when it comes before 0.6 or after 1.75 of the fleet's middle time to that mark, counted from the gate opening. This needs at least 10 boats.
2. *Boats that retired.* Where a course uses the same marks twice, a boat that stopped after one lap was given the second lap's marks. Ties now go to the earliest marks of the course.
3. *Two marks close together.* A boat that rounded the first mark, then the second, and came back past the first was timed on the way back, or lost the first mark. The pass on the way in can now be used.

**The largest gaps were the viewer's, not ours.** An earlier version of this page blamed our times for all of them. In Race 8 the viewer has GBR 9283 at Mark 1 after 5711 s; we have 989 s, the fleet's middle is 1005 s, and our times for that boat run in order through every mark to a finish at 4146 s. The same holds for FRA 9075 and USA 9247 in Race 8 and FRA 9031 and GBR 8964 in Race 5. This is a judgement from GPS, not an official ruling.

Gaps over 60 s that remain:

| Race | Boat and mark | Which looks right |
|---|---|---|
| 5 | FRA 9031, GBR 8964: Mark 1A and Gate 3 | Ours |
| 8 | FRA 9075, GBR 9283, USA 9247: Mark 1; FRA 9075 also Mark 1A | Ours |
| 10 | USA 9262 Gate 3; AUS 9278 second beat | Ours. Neither boat has a start or first beat |
| 2 | GBR 8383 Gate 3, 292 s | Not known; we mark it ambiguous |
| 3 | GBR 7144 and SWE 9181 Gate 3, 148 and 125 s; BEL 9121 Mark 1, 64 s | Not known. All three stopped after the gate |
| 9 | GBR 8970 Mark 1A, 87 s | Probably the viewer: the boat rounded wide, then came back |

No time for USA 9252 changed in any race, and no race top 15 changed. All ten races were rebuilt with the fix. USA 9252 was 56th by GPS in Race 2 and 10th in Race 3, not 57th and 11th as first written here: the earlier count included a boat that had not sailed the whole course.

## Boat groups without a published result

Only Race 1's scores are in the repository. For the other races:

- The **overall top 15** is still the published one.
- The **race top 15** is the first 15 boats to finish by GPS. The page title says so, the published result reads "not published (10 by GPS)", and no published rank is ever filled in.
- A boat missed at more than one mark is not counted as finishing. In Race 3 this removed GBR 8383, which crossed the finish after about half an hour without rounding the course.
- The three reviewed sail aliases from Race 1 are reused. The crew names on those three tracks are the same in all ten races.

## Time taken (T15a)

From starting the command to a finished page, with nothing reused. Intel i7-11370H laptop (4 cores, 8 threads), Windows 11, Python 3.14.0, with other programs running.

| Race | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Boats | 91 | 91 | 89 | 89 | 89 | 89 | 89 | 89 | 87 | 88 |
| Seconds | 97 | 111 | 106 | 133 | 105 | 23, no page | 100 | 117 | 96 | 123 |

Race 1 ran alone. The others ran two at a time. In an earlier trial on a busier computer, races 1 and 2 took 213 and 221 s. Not measured: downloading the files from the race viewer, and reading the page as a debrief.

## On race day

Tried with Race 2's real files and every standing removed, as if racing had just finished: 1 min 48 s, and the page opened without errors for all 16 boats on it. For USA 9252 it still answers 6 questions, partly answers 14, and 5 are not ready. A made-up race with only tracks and a course file was also built through `race.cmd`.

What each missing file costs:

| Missing | What is lost |
|---|---|
| Published race result | The race group is by GPS order, before penalties |
| Overall standings | The overall top 15 is empty, and those columns say "Not known" |
| Split times | Mark times are not cross-checked |
| `manifest.csv` | Changes to the tracks since the download cannot be detected |
| A boat's track | That boat is left out and named |
| Course file | Everything except the track replay |

## Limits

- It expects 505 gate starts, with viewer tracks named `PIN` (guard boat) and `Committee Vessel` (limit). Another event may use other names; the start and legs then fail with a message naming the missing track.
- Tracks must be `.kml.gz`, named like `USA-9252.kml.gz`.
- Course files of races not listed in `config/races.json` cannot be checked against an original.
- Thresholds were set on Race 1 and have not been retuned.

## Reproduce

```sh
python -m coach.race <hayling data>/race2-fleet <hayling data>/race2-course/course.json --open
python -m unittest discover -s tests -v
```
