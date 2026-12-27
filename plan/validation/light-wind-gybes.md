# Gybes in light wind - races 7 to 10

Private engineering evidence for T10b and T21. Status: **implemented; owner review pending**. The new limits are **proposed**, not approved. Everything is an estimate from GPS.

> **Changed on 28 December 2026.** The rule below, that a turn counts when the boat held one side before it and the other after it, now applies on every beat and run, not only where the two courses are close. The limits are the same. Slower turns are looked for as well, down to the 1.5 deg/s already used at marks. Everything measured below is from before that change.

## Summary

- **160 more gybes found** on the six light-wind runs, 615 before and 775 now. No gybe found before was lost.
- **Two gybes in a row onto the same side**, which means one between was missed, fell from 13 of 261 pairs to 5 of 350. In Race 7 it fell from 7 of 56 to 0 of 90.
- **Time on an unknown side** fell on all six, for example from 15.0% to 7.9% on Race 7 leg 2.
- **Races 1 to 5 are unchanged**, in every stage.
- **Not all are found.** An independent count still has 101 side changes that we do not list as gybes, down from 248.

## The problem

A turn had to be at least 40 deg, and begin and end at least 15 deg from the middle of the fleet's two courses. Those limits came from Race 1, where the two downwind courses are 75 deg apart. In light wind they are 51 to 65 deg apart, so each side is only 25 to 32 deg from the middle.

## Method

`coach/maneuvers.py` and `coach/tacks.py`, limits in their two config files.

1. **Scale.** The distance between the fleet's two courses on the leg, divided by 75 deg, and never more than 1. At 75 deg or wider nothing changes.
2. **A smaller or gentler turn** counts on a closer leg only if all of these hold:
   - it is at least 40 deg times the scale, at 3 deg/s times the scale or faster;
   - the turn itself crosses the middle;
   - for 24 s before and 24 s after, at least 80% of the time is on the right side of the middle;
   - over those 24 s, one side is at least 15 deg times the scale from the middle, and the other at least 5 deg times the scale;
   - all of that is inside the leg and has no GPS gap.
3. **Side of the run.** Sailing within 15 deg times the scale of the middle is "unknown".

Most accepted this way carry `basis: narrow_courses_held`. The rest pass the old limits once the gentler turn is seen. Turns that pass neither rule stay unclassified with the old reason.

Why one side may be weak: scaled limits on both sides still missed boats that ran almost straight down the middle for a while before or after the gybe. Requiring both sides to be clear found 109 more gybes, not 160.

| Proposed setting | Value |
|---|---:|
| `full_limits_separation_deg` (both files) | 75 |
| `narrow_hold_s` | 24 |
| `narrow_held_share` | 0.8 |
| `narrow_weaker_side_deg` | 5 |

## Before and after

"Same side" is consecutive gybes on one leg that go onto the same side. Only the first six rows have courses closer than 75 deg.

| Race, leg | Courses apart | Gybes | Same side / pairs | Unknown time |
|---|---:|---:|---:|---:|
| 7, leg 2 | 51 | 103 -> 147 | 3/41 -> 0/68 | 15.0 -> 7.9% |
| 7, leg 4 | 52 | 76 -> 96 | 4/15 -> 0/22 | 14.1 -> 7.6% |
| 8, leg 5 | 65 | 143 -> 165 | 4/71 -> 1/84 | 9.2 -> 6.6% |
| 9, leg 2 | 57 | 78 -> 112 | 2/27 -> 2/49 | 13.0 -> 8.5% |
| 9, leg 5 | 63 | 99 -> 119 | 0/44 -> 0/54 | 12.6 -> 8.7% |
| 10, leg 3 | 64 | 116 -> 136 | 0/63 -> 2/73 | 19.2 -> 14.8% |
| 8, leg 3 | 96 | 245, same | 0/163, same | 5.1%, same |
| 10, leg 5 | 88 | 147, same | 2/83, same | 7.5%, same |

| Whole race | 1 | 2 | 3 | 4 | 5 | 7 | 8 | 9 | 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Gybes before | 204 | 311 | 197 | 411 | 209 | 179 | 388 | 177 | 263 |
| Gybes now | 204 | 311 | 197 | 411 | 209 | 243 | 410 | 231 | 283 |
| Same side before | 1/63 | 0/171 | 0/61 | 5/251 | 2/129 | 7/56 | 4/234 | 2/71 | 2/146 |
| Same side now | 1/63 | 0/171 | 0/61 | 5/251 | 2/129 | 0/90 | 1/247 | 2/103 | 4/156 |

Race 10 got two new same-side pairs because a gybe was found on each side of a very slow one that is still missed. Of the 160, 71 were listed as unclassified turns before and 89 were not listed. The number of tacks did not change in any race.

## Races 1 to 5

- Every two-sided leg is 75.01 deg or wider, so the scale is exactly 1 and the new rule cannot run. Race 1 leg 3 is only just over: a small rise in the 75 would change it.
- All stages were rebuilt and compared with the baseline value by value. In each race 6 of the 21 stage files are byte-identical. The other 15 differ only in settings, method name and input hashes.
- No debrief answer changed in any of the five.

## Are the new gybes real?

- **Independent count.** A separate script (not committed) splits each run into port and starboard with a best-path fit to the fleet's two courses, without any turn or side limit. It uses the same tracks and fleet courses, so it tests completeness, not truth.

| Six light-wind runs | Before | Now |
|---|---:|---:|
| Side changes also listed as a gybe | 602 | 749 |
| Listed as unclassified | 76 | 9 |
| Not listed | 172 | 92 |
| Gybes with no matching side change | 13 | 26 |

- **Held time.** Of the 125 accepted by the new rule, 86 have more than 2 minutes on both sides by that count, 21 have 1 to 2 minutes, 5 have 30 to 60 s, and 13 have no match.
- **The 13 without a match** were looked at one by one. All cross the middle. Some are just before a mark; others go across for 24 to 36 s, 10 to 15 deg past the middle, and come back. Those short ones are the doubtful group.
- **Wobble test.** The middle was moved on purpose to where nobody gybes: onto each of the fleet's courses, and 60% of the way there. The rule then accepted 42 wobbles over 24 leg tests, 1.75 a leg, against 21 gybes a leg it really accepted. So perhaps 1 in 12 of those is a wobble. This is a harsh test, because boats spend far more time there than near the middle.
- **Cost.** Of those 125, the 107 that could be measured lost 5.3 m in the middle case (half between 1.1 and 9.8), against 4.5 m (-1.1 to 9.6) for the 537 others on the same runs. They cost what gybes cost. The noise for one gybe is about 4 to 7 m, so this is weak proof for any single one.

## Other settings tried

Six light-wind runs together. "Wobbles" is the test above.

| Change | Gybes | Same side / pairs | No matching side change | Wobbles |
|---|---:|---:|---:|---:|
| Before | 615 | 13/261 | 13 | - |
| **Chosen** | 775 | 5/350 | 26 | 42 |
| Both sides clear (weaker side 15) | 724 | 7/324 | 14 | 17 |
| Weaker side 10 | 758 | 6/341 | 23 | 31 |
| Weaker side 3 | 777 | 5/350 | 26 | 42 |
| Hold 12 s | 771 | 8/351 | 32 | 57 |
| Hold 30 s | 766 | 7/343 | 21 | 40 |
| Hold 36 s | 762 | 7/338 | 17 | 33 |
| Held share 90% | 755 | 9/339 | 22 | 32 |

Hold 36 s is the safer choice if a false gybe is worse than a missed one: 13 fewer gybes and about a fifth fewer wobbles.

For the side of the run, scaling the 15 deg limit left 8.8% unknown on these runs and added few false side changes (10 to 19). Halving it again left 3.5% but added 68, so it was not taken further.

## USA 9252

Six more gybes, all checked against the raw track text with a separate script. Courses are over the ground, 15 s averages.

| Race, leg | Time (UTC) | Before -> after (deg from the middle) | Was | Lost |
|---|---|---|---|---:|
| 7, leg 2 | 12:38:57 | +29 -> -14 | unclassified | -0.5 m |
| 8, leg 5 | 15:01:30 | -46 -> +2, then about +10 | unclassified | 11.2 m |
| 8, leg 5 | 15:08:16 | +22 -> -17 | not listed | 18.6 m |
| 8, leg 5 | 15:13:48 | +15 -> -22 | not listed | not known |
| 9, leg 2 | 11:54:34 | +11 -> -44 | not listed | -8.6 m |
| 9, leg 5 | 12:29:44 | +13 -> -38 | unclassified | 5.3 m |

- Gybes: Race 7 from 1 to 2, Race 8 from 7 to 10, Race 9 from 4 to 6. Race 10 stays at 9.
- Unknown side: Race 8 leg 5 from 152 to 87 s, Race 9 leg 2 from 90 to 51 s, Race 9 leg 5 from 45 to 15 s.
- In Race 8 the loss at Mark 4 (+2 s) is no longer given, because a gybe is now seen just before the mark.
- Downwind angle against the leaders (E12) moves by up to 2.3 deg, because low sailing that was left out now counts for everyone. Across races, "higher on the runs than the overall top 15" goes from 2.6 to 3.8 deg in the middle race, still 8 of 9.

## Limits

- Still missed: turns slower than the scaled rate, boats that sail within a few degrees of the middle for minutes, and gybes within 24 s of a mark or a GPS gap.
- One middle line is used for a whole leg. On Race 10 leg 3 and Race 8 leg 5 the fleet sailed at two different angles on each side, so the wind probably changed there and one middle fits less well. This is a guess from GPS.
- A gybe inside a mark rounding still needs 15 deg each side.
- The limits were chosen on the same four races they are tested on.

## Owner must review

1. The six USA 9252 gybes above, against the replay.
2. Is a side held for only 24 s a gybe to you, or should it be longer?
3. The four proposed settings.

## Reproduce privately

```sh
python -m coach.race <hayling data>/race7-fleet <hayling data>/race7-course/course.json
python -m unittest discover -s tests -v
```
