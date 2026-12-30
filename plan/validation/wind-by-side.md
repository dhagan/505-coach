# Can the fleet's speed say which side had more wind? (C3)

**No.** Tested on 25 December 2026 on all 20 beats of the ten Hayling races, 65 to 85 boats a beat. C3 stays "not enough data".

The owner agreed to an estimate from relative speeds, if it held up.

**Method.** Each boat's speed each minute, against its own average on that beat and tack, less what the whole fleet did in that minute on that tack. Then how that changes from left to right across the course.

| Check | What it should show | Result |
|---|---|---|
| Two halves of the fleet, taken apart | The same side, if there is a real pattern | 19 of 20 beats agree, correlation 0.85 |
| Port tack against starboard tack | The same side, if it is wind strength | 7 of 20 agree, correlation 0.03 |
| Against the side that paid, where one clearly did | Usually the same | 4 of 9 |

So there is a real pattern across the course, but it is not wind strength: more wind would speed up both tacks on that side. Tide, wind direction and boats easing for a layline could each do it.

The differences are also small, 2.6% across 500 m at most.

**What would settle it:** wind measured at two places on the course at once, for example on the committee boat and the windward mark.

## Leg by leg, 30 December 2026

The test above asked whether it works on every beat. It doesn't. The owner's point: where it can be determined, say so. So each leg is now tested on its own, by `coach/pressure.py`, and most fail.

Boats are compared in the same minute on the same tack. Each boat's usual speed on the race's other legs of the same kind is taken off, and boats near a layline are left out. A side is named only if boats there were at least 0.2 kn faster for each 100 BL, towards the mark too, and on **each** tack by twice that tack's own doubt.

As a check, the fleet was split at random into two halves 30 times. "Agree" is how often both halves, on both tacks, gave the same side.

| Leg | More pressure | Port | Starboard | Agree | Side that paid |
|---|---|---|---|---|---|
| Race 2 Beat 1 | Left | 0.21 kn | 0.31 kn | 30 of 30 | Left |
| Race 2 Run 1 | Right | 0.44 | 0.75 | 30 of 30 | Right |
| Race 2 Run 2 | Right | 1.35 | 2.24 | 30 of 30 | Right |
| Race 7 Beat 2 | Left | 0.28 | 0.37 | 29 of 30 | No clear side |
| Race 7 Run 2 | Right | 0.27 | 0.44 | 29 of 30 | Right |

Race 10 Run 1 just misses: 0.29 kn on port, a hair under twice its doubt, and 0.99 on starboard. Race 8 Beat 2 is clear on both tacks but too small, at 0.14 kn. On Race 8 Run 2 the faster side did not get to the mark faster.

Still not proof of wind: GPS speed has the current in it.
