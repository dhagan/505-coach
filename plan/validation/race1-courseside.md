# T29 - Race 1, side of the beat

Private engineering evidence. Status: **implemented for beats; owner review pending**. Nobody has checked these by hand.

## Method

`coach/courseside.py`, thresholds in `config/courseside-defaults.json`.

1. One middle line per beat for the whole fleet: from the middle of where boats began the leg to the windward mark. Left and right are looking at the mark. Within 50 m counts as the middle.
2. Did a side pay? Compare how far right each boat sailed with its leg time, after allowing for regatta standing. Shuffling 2,000 times gives the chance of a link that strong by luck; under 5% is called clear.
3. The long tack is the one that needs more than 55% of the route, from the fleet's average courses.

## Race 1

| Average place | USA 9252 | Race top 15 | Overall top 15 | Fleet |
|---|---:|---:|---:|---:|
| Leg 1 | 715 m left | 335 m left | 226 m left | 114 m left |
| Leg 4 | 367 m right | 367 m right | 295 m right | 333 m right |

- **Neither side clearly paid on either beat** (chance 10% on leg 1 and 15% on leg 4, 80 boats each).
- On leg 1 USA 9252 went much further left than the top boats, up to 1,364 m from the middle. This race cannot say whether that cost anything.
- On leg 1 starboard was the longer tack, but only just (56%). USA 9252 spent 97% of the first half on it; the middle of the race top 15 spent 73%. On leg 4 the tacks were about equal.

## Checks

- With places dealt out at random, the test called a side clear 6 times in 100 on leg 1 and 2 in 100 on leg 4. About 5 is expected.
- Two runs were byte-identical (`29e4552c2a4e...`).

## Limits

- Runs are not covered, so question 20 is still open.
- "Not clear" does not mean the sides were equal. A small gain could be missed.
- A wind shift during a beat can change which tack is the long one.

## Owner must review

1. Did you choose the left on leg 1, or were you forced there?
