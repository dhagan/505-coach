# T23 - Race 1, what each tack and gybe cost

Private engineering evidence. Status: **implemented; owner review pending**. Nobody has checked these turns by hand.

## Method

`coach/turncost.py`, thresholds in `config/turncost-defaults.json`.

1. Window: 9 s before the turning phase to 21 s after it.
2. Benchmark: the boat's own progress up or down the estimated wind in the 30 s on each side of that window, at least 15 s, clear of other turns.
3. Loss: progress the boat would have made at the before rate until mid-turn and the after rate from there, minus what it made. Seconds divide by the average rate.
4. Anything too close to another turn, a mark or a GPS gap is unknown.
5. Losses are kept per turn and SHALL NOT be added again in R03.

## How good is one number?

The same sum on straight sailing, where the answer should be zero:

| | Samples | Middle | Spread |
|---|---:|---:|---:|
| Upwind | 1,451 | +0.3 m | 4.1 m |
| Downwind | 641 | -2.0 m | 10.0 m |

One tack is known to about 4 m and one gybe to about 10 m. The middle of several is better.

## Race 1

| Middle loss | USA 9252 | Race top 15 | Overall top 15 | Fleet |
|---|---:|---:|---:|---:|
| Tack | 10 m, 4.3 s (9 measured) | 9.9 m, 4.1 s | 8.4 m, 3.6 s | 10.6 m, 4.8 s |
| Gybe | 22 m, 4.5 s (4) | 21.2 m, 4.0 s | 20.4 m, 4.0 s | 19.2 m, 3.8 s |

- **USA 9252's tacks cost about the same as the top boats'.** No difference between turning onto port (11 m) and onto starboard (10 m) can be told from this few.
- The costliest gybe was the one on leg 5, at 13:09:01: 48 m, more than twice the usual and well beyond the noise.
- On leg 4 the boat tacked 7 times against a typical 3.5. At about 4 s each that is roughly 15 s. This multiplies two medians; it is not a measured total and does not say the extra tacks were wrong.
- 744 of 945 tacks and gybes could be measured: 574 tacks and 170 gybes.
- Two runs were byte-identical (`e6fe2b4d0ea4...`).

## Limits

- A wind change during the turn looks like a gain or a loss.
- Turns inside mark roundings are not included, and roundings have no cost yet.
- T23 also asks for ranked turns and overlaid tracks. Both are on the page; overlays are for the chosen boat only.

## Owner must review

1. The leg 5 gybe at 13:09:01: what happened?
2. Are 9 s before and 21 s after the right span for a 505 tack?
