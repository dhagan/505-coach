# T34 - Race 1, the top of each beat

Private engineering evidence. Status: **implemented; owner review pending**. Nobody has checked these approaches by hand.

## Method

`coach/topcone.py`, thresholds in `config/topcone-defaults.json`. Starts when the boat last came inside 300 m, and separately 400 m, of the windward mark; ends at its T10a rounding time. The owner has not chosen between the two distances.

- **Side** is judged looking upwind from below the mark, from T21's wind estimate (moving on leg 4, one direction on leg 1). Within 5 deg of the middle is "middle".
- **Shortest route** is what was left to sail on the fleet's two courses from where the boat came in. On a layline it equals the distance; from the middle it is far more. Without it, arriving in the middle looks like slow sailing.
- **Places** compare the order at the circle with the order at the mark, among the same boats.

## Race 1, last 300 m

| | Came in from | Time | Tacks | Shortest route | Sailed | Places |
|---|---|---:|---:|---:|---:|---:|
| Leg 1, USA 9252 | left | 2:00 | 2 | 381 m | 395 m | -2 |
| Leg 1, race top 15 (13 boats) | - | 1:55 | 1 | 381 m | 397 m | +2 |
| Leg 4, USA 9252 | right | 2:08 | 2 | 451 m | 516 m | -2 |
| Leg 4, race top 15 (14 boats) | - | 1:27 | 0 | 304 m | 308 m | +0.5 |

- **Leg 4.** USA 9252 took about 41 s longer than the middle top boat. Most top boats arrived already on the layline. The shortest route from where USA 9252 came in was about 147 m longer, and it sailed a further 64 m beyond that, against about 4 m for the top boats.
- **Correction from T25, 2026-12-24.** Most of that 41 s is where boats came in, not how they sailed. Boats with one or two tacks still to make took a middle 140 to 143 s, so USA 9252 was quicker than them at 128 s. Measured straight upwind, its last tenth of the leg was 9th fastest of 81. See [places](race1-places.md).
- **Sides, whole fleet.** Boats from the right typically gained places and boats from the left lost them: leg 1 +3 (45 boats) against -4 (30); leg 4 +1 (67) against -4 (9). In the race top 15 on leg 1 it was the other way round, on 6 boats against 4, so do not read this as a rule.
- 319 of 324 approaches could be measured. 3 lacked GPS at the circle and 2 during the approach.
- Two runs were byte-identical (`f28040ff94fc...`).

## Limits

- Reaching the circle at the same time does not mean level: a boat in the middle has further to go. Places therefore favour boats on the layline.
- Clear air, traffic and wind differences are not separated.

## Owner must review

1. 300 m or 400 m?
2. Leg 4: do two tacks and a detour inside the last 300 m match what you remember?
