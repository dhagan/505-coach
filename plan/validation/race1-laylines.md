# T28 - Race 1 laylines and overstanding

Private engineering evidence. Status: **implemented; owner review pending**. Nobody has checked these overstands by hand.

## Method

`coach/laylines.py`, thresholds in `config/laylines-defaults.json`. Inputs are hash-checked T10a legs, T10b maneuvers and T06 cohorts. Tacks, sides and the wind-shift verdict come from T21 (`coach/tacks.py`), so the two agree.

1. **Courses.** Every minute, the fleet's median port and starboard course over the ground, from boats clear of maneuvers, at least 5 a side. Each boat's last tack is left out because it is steered for the mark. The boat's own usual difference from the fleet is added.
2. **Layline.** The boat's remaining track to the mark is split along those two courses. When the part along its present tack goes negative, it is past the line.
3. **How sure.** The spread is how far whole tacks strayed from what the boat's other tacks predicted. It was 4.4 deg port and 4.1 deg starboard on leg 1, and 3.0 and 2.6 deg on leg 4.
4. **Counting.** An overstand counts only if the boat was past the line even with the other tack pointing lower by that spread, and held on for 10 s or more. Briefer ones are "short"; uncertain ones are "possible". Both are kept but not counted.
5. **Cause.** Offered only where T21 supports a shift (leg 4): would the boat still have been past the line with the courses from when its tack began?
6. **Extra metres.** Distance past the line, plus the straight line to the mark, minus what the other tack would have been from the line. Extra seconds divide that by the boat's own upwind speed.

The **10 s threshold is a placeholder**. The owner has not set one.

## Race 1

| | Leg 1 | Leg 4 |
|---|---:|---:|
| Inside the lines | 299 | 301 |
| Overstood | 8 | 22 |
| Short | 10 | 11 |
| Possible | 21 | 20 |
| Could not be judged | 75 | 32 |
| Race top 15 boats that overstood | 0 of 13 | 5 of 15 |
| Overall top 15 boats that overstood | 0 of 13 | 4 of 14 |

Every overstand with a known cause was sailing past the line; none was put down to a shift.

**USA 9252: no clear overstand.** All 3 tacks before the last on leg 1 were inside. On leg 4, 6 of 7 were inside. Tack 7, on port, ended about on the line (1 m past), 245 m from the mark, and is too close to call. Overstanding does not explain the extra distance on leg 4.

## Independent check

If the calls are right, boats that overstood should reach the mark without tacking again, sailing lower and faster than usual. The method does not use what happens after the tack.

| Call | Tacks | No more tacks needed | Next tack, course | Next tack, speed |
|---|---:|---:|---:|---:|
| Overstood | 30 | 100% | 4.9 deg lower | 0.31 m/s faster |
| Short | 16 | 100% | 6.1 deg lower | 0.07 m/s faster |
| Possible | 40 | 88% | 2.4 deg lower | 0.02 m/s faster |
| Inside | 580 | 7% | 0.3 deg higher | 0.01 m/s slower |

Course and speed are medians against the boat's other tacks on that side. This uses the same tracks, so it supports the calls but does not replace a review.

## Checks

- Made-up fleet: a boat held 60 s past the line is timed within 6 s and its extra distance measured within 20 m. Tacking on or before the line gives nothing. 9 s late is kept but not counted.
- Two Race 1 runs were byte-identical (`3408c2ce3c33...`).

## Failed attempt

Leaving out last tacks made leg 1's shift test pass, against T21's own verdict. The verdict now comes from T21's calculation, and the reduced set is used only for the courses.

## Limits

- 107 tacks could not be judged, mostly where too few boats were on both tacks at once.
- Two port-starboard medians describe the whole course. A boat in different wind or current gets a line that is a little wrong.
- Extra seconds ignore speed gained by easing off, so they are an upper estimate.
- Holding on for clear air or room at the mark looks the same as overstanding.

## Owner must review

1. How long is a short overstand? 10 s is only a placeholder.
2. USA 9252 leg 4 tack 7: does "about on the line" match what you remember?
