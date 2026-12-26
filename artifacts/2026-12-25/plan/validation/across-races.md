# Across races: what USA 9252 does the same way every time

Private engineering evidence for question 25 (T33, part of T14a). Status: **implemented; owner review pending**. Everything is an estimate from GPS.

## Method

`coach/habits.py`, thresholds in `config/habits-defaults.json`. Run by `coach.race` after each build, or by itself with `python -m coach.habits`.

1. **Races.** Every race of one event built by `coach.race` with legs. Race 6 has none and is named as left out.
2. **Rivals.** The published overall top 15: the same boats in every race, not chosen by that race's result. USA 9252 was 21st overall, so it is not one of them.
3. **One number per race and measure**: USA 9252 minus the middle of those boats, however many legs the race had. A boat counts on a beat measure only if it was measured on every beat. At least 5 rivals are needed. Time lost to distance, speed and turns comes from the [time split](race1-timesplit.md) and is against their average. Angle and progress come from matched sailing in `coach/straightline.py`.
4. **Repeats** means a fair coin would give a split this uneven, either way, at most 5% of the time: 8 of 9, 8 of 8, 7 of 7 or 6 of 6. Ties do not count.
5. **What to practise** may name only costs in seconds that repeat as losses, largest first, two at most. Extra distance or speed counts only where the two together also repeat as a loss, because sailing low and fast shows up as both.

The 24 measures and the rule were written before any result was seen. Afterwards only two labels changed: the run angle is measured from the wind, so a smaller angle is higher, not deeper as first labelled.

## Result, races 1 to 5 and 7 to 10

- **No cost in seconds repeats**, so nothing is named as the thing to practise.
- **Lower on the beats in 8 of 9 races**, by 1.2 deg in the middle race. Not in Race 5. Less progress upwind in 6 of 9.
- **Higher on the runs in 8 of 9 races**, by 2.6 deg in the middle race. Not in Race 8. Less progress downwind in 7 of 9.
- Largest usual cost: extra distance on the beats, 77 s in the middle race, but a loss in only 6 of 9.
- More tacks per beat in 6 of 7 races where it is known, one short of the rule.

Both angle patterns hold, 8 of 9 the same way, when the race top 15 is used instead.

## Limits

- With 24 measures, about one could pass by luck alone. Two passed.
- The nine races were sailed on five days (1 and 2, 3 and 4, 5, 7 and 8, 9 and 10). Races on one day share wind and tide, so the evidence is weaker than nine separate tries.
- Angles are over the ground and against a wind direction estimated from the fleet. Current moves them. Matched sailing removes most of that, not all.
- Top boats are better on average, so being behind them is expected. It does not show that copying their angle would help.
- Building several races at the same time can leave some out of the comparison. Run `python -m coach.habits` afterwards.
