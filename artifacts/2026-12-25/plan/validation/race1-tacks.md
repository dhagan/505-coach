# T21 and T27 - Race 1 tacks, headers and lifts

Private engineering evidence. Status: **implemented; owner review pending**. Nobody has checked these tacks or headers by hand.

**Doubt added 2026-12-24:** wind stations do not back the leg 4 wind shift, so its headers and lifts are doubtful. See [race1-windcheck.md](race1-windcheck.md).

## Method

`coach/tacks.py`, thresholds in `config/tacks-defaults.json`. Inputs are the T10a event graph and T10b maneuvers, hash-checked.

1. **Side.** Each GPS edge is port or starboard by which of the fleet's two courses it follows (15 to 90 deg from the leg's middle course). Turning time is the execution phase only. Gaps, unresolved turns and legs with one main course are unknown. The four parts cover the leg exactly once.
2. **Fleet shift, beats only.** Every 60 s, over 120 s windows, take the median port course and median starboard course of boats clear of maneuvers, with at least 5 boats a side. The wind estimate is the middle of the two.
3. **Agreement test.** A shift is used only if port and starboard medians move together: correlation of at least 0.5 on non-overlapping windows, taking the weakest of the possible window sets. If boats only change their angle, the two sides move apart and nothing is claimed.
4. **Header or lift.** The estimate against this boat's own average on that beat, 2 deg or more either way. A clockwise shift lifts starboard and heads port.
5. **Own course.** The boat's median course on the tack against its own average on that side is shown as support or doubt. It never creates a header by itself.

## Race 1 results

| Leg | Type | Agreement | Headers and lifts |
|---|---|---:|---|
| 1 | beat | 0.19 | Not claimed |
| 3, 5 | run | - | Not estimated |
| 4 | beat | 0.74 | Claimed: the wind went left about 8 deg over the fleet's time on the leg |

- 85 boats have at least one leg. Port, starboard, turning and unknown add up to the T10a leg time for every boat and leg.
- Two runs were byte-identical (`61a6bf3dd174...`), about 6 s each.
- The middle courses agree without being told to: the beats point at 204 deg (both), and the runs come from 206 and 205 deg.
- Leg 4, all boats: 124 tacks mainly headed, 76 mainly lifted, 232 near average, 21 unknown. Where the boat's own course could be judged on a headed or lifted tack, it agreed on 108 of 158. That boat is part of the fleet, so this is support, not independent proof.

### USA 9252

| Leg | Starboard | Port | Turning | Unknown | Starboard share | Race top 15 | Overall top 15 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 beat | 10:53 | 7:42 | 0:49 | 0:04 | 59% | 58% (13 boats) | 58% (13) |
| 3 run | 3:48 | 4:24 | 0:35 | 0:00 | 46% | 44% (14) | 43% (13) |
| 4 beat | 9:33 | 11:42 | 0:57 | 0:00 | 45% | 47% (15) | 47% (14) |
| 5 run | 5:30 | 4:30 | 0:20 | 0:13 | 55% | 56% (15) | 56% (14) |

Leg 4: about 4:10 headed and 1:50 lifted, of 20:54 that could be judged. The longest was tack 1 on port, about 2:10 of 4:32; the boat's own course did not clearly show it.

## Failed attempt

The first agreement test sampled every second window and passed leg 1 at 0.54. Starting one window later gave 0.19. The test now keeps the weakest set, and leg 1 is no longer claimed.

## Checks

- Unit tests use a made-up fleet with a known 8 deg swing. The swing is recovered within 2 deg, and each tack gets the right header or lift. With no swing, or with both sides only changing angle, nothing is claimed.
- The page was looked at with Race 1 data, and checked in a browser with made-up data at desktop and phone width.

## Limits

- One wind for the whole fleet at a time. A shift on one side of the course only is missed.
- Current moves ground tracks too and is not separated. No wind speed is estimated.
- Agreement on leg 4 rests mostly on one slow swing, not many separate shifts.
- 2 deg is near the noise of 3 s fixes, and the thresholds were set on Race 1 only.
- T27 also asks how a boat responded to each shift. That is not built.

## Owner must review

1. Does "wind went left during the second beat" match what you remember?
2. Tacks 1, 2, 6, 7 and 8 on leg 4: do the header and lift labels look right?
3. Is 2 deg the right threshold for a header worth mentioning?
