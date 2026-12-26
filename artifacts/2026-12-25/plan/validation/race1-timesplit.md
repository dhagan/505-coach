# T24 - Race 1, where the time went

Private engineering evidence. Status: **implemented and on the results page; owner review pending**. Nobody has checked these by hand.

## Method

`coach/timesplit.py`, thresholds in `config/timesplit-defaults.json`.

1. A leg's time is the time lost in turns (from [T23](race1-turncost.md)) plus distance divided by speed between turns.
2. The boat is set beside each other boat in the group, one at a time. Turns, distance and speed then add up exactly to the difference in leg time. Neither boat is treated as the starting point, so swapping them only changes the sign.
3. The page shows the average over those boats. A cause is called clear when it is at least twice its standard error.
4. Boats with GPS for less than 98% of a leg are left out of that leg.

## Race 1, USA 9252 against the other race top 15 boats

Seconds; plus means it cost time. "nc" means not clear.

| Leg | Boats | In all | Sailing further | Speed | Turns | Extra distance |
|---|---:|---:|---:|---:|---:|---:|
| 1 beat | 12 | +42 | +31 nc | +8 nc | +3 nc | 110 m |
| 2 short | 13 | -2 | -1 nc | -1 nc | 0 | -7 m |
| 3 run | 13 | +20 | +18 | -4 nc | +6 | 122 m |
| 4 beat | 13 | +53 | +60 | -15 nc | +9 | 225 m |
| 5 run | 14 | +22 | +28 | -11 | +4 | 192 m |
| 6 short | 14 | -2 | -1 | -1 | 0 | -6 m |

- **Sailing further is the clear cost on legs 3, 4 and 5.** Speed was not a clear cost on any leg, and on leg 5 it was a clear gain.
- Turns were a clear but smaller cost on the same three legs.
- Leg 1 was 42 s slower, but the top boats differ too much from each other to say which cause it was.
- This does not say why the route was longer. Lower angles, overstanding, extra tacks and going out to one side all look the same here.

## Checks

- Two runs were byte-identical (`8dac6f1519f7...`).
- Extra distance measured a second way, from positions a fixed time apart so that GPS jitter cannot inflate it:

| Leg | Every fix | 5 s | 10 s | 20 s |
|---|---:|---:|---:|---:|
| 1 | 110 m | 115 m | 98 m | 107 m |
| 3 | 122 m | 119 m | 115 m | 110 m |
| 4 | 225 m | 207 m | 192 m | 137 m |
| 5 | 192 m | 188 m | 189 m | 193 m |

Leg 4 is the least certain amount, though always extra. Coarser steps cut the corner at each tack, and USA 9252 tacked more often than the top boats, so some fall is expected. That explanation has not been tested.

## Limits

- One tack on leg 4 and two on leg 1 could not be measured. Turns that could not be measured, and turns inside mark roundings, fall under speed and distance.
- Boats sailed each leg at different times, in different wind and tide.
- These are averages. Question 1 on the page uses the middle boat, so its leg gaps differ (44 s on leg 4 there, 53 s here).

## Owner must review

1. Does "fast but further downwind" fit how you like to sail the runs?
