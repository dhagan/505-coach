# All ten Hayling 2026 races, built with one command

Status: run on real tracks on 2026-12-24, from commit `e491c3f`. Nothing here has been reviewed by hand. Everything is an estimate from GPS.

## Summary

- **Race 1 is unchanged.** All 17 stage outputs and the results page are byte-for-byte the same as before this work, on the same computer and checkout.
- **Nine of ten races build a results page.** Race 6 gives only a track replay, because its course file has the wrong start date.
- **Races 7, 8, 9 and 10 have no tack, gybe, layline, side or shift analysis.** The method could not tell upwind from downwind legs there.
- **A few mark times are badly wrong**, by up to 79 minutes, and are not marked as doubtful. See "Wrong mark times".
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
| Tacks and gybes | yes | yes | yes | yes | part: not leg 3 | - | none | none | none | none |
| Headers and lifts | leg 4 | leg 4 | leg 4 | leg 1 | none | - | none | none | none | none |
| Straight-line speed | yes | yes | yes | yes | yes | - | none | none | none | none |
| Laylines | yes | yes | yes | yes | yes | - | none | none | none | none |
| Top of the beat | yes | yes | yes | yes | yes | - | none | none | none | none |
| Cost of tacks and gybes | yes | yes | yes | yes | part: not leg 3 | - | none | none | none | none |
| Gate start | yes | yes | yes | yes, not USA 9252 | yes | - | part | part | part | part |
| Side of the beat | yes | yes | yes | yes | yes | - | none | none | none | none |
| Places | yes | yes | yes | yes | yes | - | yes | yes | yes | yes |
| Answer to shifts | leg 4 | leg 4 | leg 4 | leg 1 | none | - | none | none | none | none |
| Wind and tide files | not run | not run | not run | not run | not run | not run | not run | not run | not run | not run |
| **Results page** | yes | yes | yes | yes | yes | **no** | yes | yes | yes | yes |
| Questions answered / partly / not ready | 6/14/5 | 6/14/5 | 7/13/5 | 4/10/11 | 6/12/7 | | 2/3/20 | 2/3/20 | 2/3/20 | 2/3/20 |

The wind and tide stage is not used by the page, so the command leaves it out.

### Why

- **Race 6.** The course file gives the start as 10 July 12:23 UTC, but the boats were tracked on 8 July from 14:17. The start is not repaired or guessed. A separate diagnostic found the gate opening at 14:23:02 on 8 July ([gate regression](gate-regression.md)); using it needs the owner's decision.
- **Races 7 to 10.** The fleet does show two courses on most legs, but it was not at least 1.25 times faster one way than the other. That speed difference is how the method recognises a run. In race 7, for example, the fleet's typical speeds on legs 1 to 4 were 2.6, 2.3, 2.6 and 2.2 m/s. Light wind would explain it, but wind was not measured.
- **Gate geometry in races 5 and 7** says "guard phase unresolved", because that stage reads only 7 minutes after the start signal. The legs stage reads the whole race and did find the starts. Nothing uses the gate stage's own output.
- **Headers and lifts** need port and starboard boats to swing together. Where they did not, the answer stays unknown.

## Checks against the race viewer

The viewer uses the same trackers, so this is a cross-check, not proof. "Same order" compares boats that both list as finishing.

| Race | Finishers, ours | Finishers, viewer | Same order | Same top 15 | Boats over 60 s apart at some mark | USA 9252 finish by GPS |
|---|---|---|---|---|---|---|
| 1 | 81 | 81 | yes | yes | 0 | published result used |
| 2 | 76 | 76 | two pairs swapped (23rd/24th, 28th/29th) | yes | 1 | 57 |
| 3 | 76 | 75 | yes | yes | 4 | 11 |
| 4 | 78 | 77 | yes | no: AUS 9278 missed, USA 9228 in | 1 | 20 |
| 5 | 85 | 83 | yes | yes | 2 | 5 |
| 7 | 85 | 82 | yes | yes | 0 | 23 |
| 8 | 85 | 76 | yes | no: RSA 8725 and USA 9228 in, AUS 9269 and USA 9284 out | 3 | 52 |
| 9 | 76 | 75 | yes | yes | 1 | 19 |
| 10 | 70 | 78 listed, 6 of them scored DNC or BFD | yes | yes | 3 | 31 |

Why the viewer leaves out boats that we see finishing, 11 of them in Race 8, is not known. A disqualification cannot be seen in GPS.

**Wrong mark times.** The largest differences are Race 8 Mark 1 (GBR 9283 by 4722 s and USA 9247 by 4686 s), Race 4 Gate 3 (GER 9258 by 4228 s) and Race 10 Gate 3 (USA 9262 by 3891 s). Our times are mostly too early, which suggests that a boat passing near the mark at another time was taken for its rounding. The cause has not been confirmed, and these are still labelled as ordinary candidates. The build command now warns when this happens. For USA 9252 the largest difference in any race is 13.8 s. The affected boats' leg times, places and group averages can be wrong.

## Boat groups without a published result

Only Race 1's scores are in the repository. For the other races:

- The **overall top 15** is still the published one.
- The **race top 15** is the first 15 boats to finish by GPS. The page title says so, the published result reads "not published (11 by GPS)", and no published rank is ever filled in.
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
