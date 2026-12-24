# T22 - Race 1 straight-line speed on port and starboard

Private engineering evidence. Status: **implemented; owner review pending**. Nobody has checked these figures by hand.

## Method

`coach/straightline.py`, thresholds in `config/straightline-defaults.json`. Inputs are hash-checked T10a legs, T10b maneuvers and T06 cohorts. Port and starboard come from T21 (`coach/tacks.py`).

1. **Clear sailing.** Only port and starboard time outside every maneuver's entry, execution and recovery. Gaps are never bridged.
2. **Measures.** Ground speed, angle to the estimated wind, and progress straight up or down that wind. JSON also holds progress along the leg line, as a separate field.
3. **Same minute, same tack.** Clear sailing is cut at fixed UTC minutes (at least 30 s used). Each minute is compared with the median of cohort boats on the same leg and tack in that minute, with at least 3 other boats. The boat itself is left out.
4. **Uncertainty.** Whole tacks, not minutes, are the independent units.
5. **Naming a weaker tack.** Needs 5 minutes-blocks and 3 tacks on each side, a gap of at least 0.1 m/s of progress, and a gap of at least 3.5 standard errors.

## USA 9252

Difference from cohort boats in the same minutes. Plus is faster or gaining.

| Point of sail | Against | Tack | Speed, m/s | Angle | Progress, m/s | Metres | Compared |
|---|---|---|---:|---:|---:|---:|---|
| Upwind | race top 15 | starboard | +0.02 ± 0.06 | 0.5 deg higher ± 2.3 | +0.04 ± 0.06 | +35 | 15:28, 5 tacks |
| Upwind | race top 15 | port | 0.00 ± 0.06 | 1.6 deg lower ± 0.95 | -0.06 ± 0.04 | -55 | 15:53, 5 tacks |
| Upwind | overall top 15 | starboard | +0.08 ± 0.06 | 1.3 deg higher ± 2.6 | +0.10 ± 0.08 | +86 | 14:51, 5 tacks |
| Upwind | overall top 15 | port | +0.05 ± 0.06 | 1.6 deg lower ± 1.1 | -0.02 ± 0.05 | -22 | 14:57, 5 tacks |
| Downwind | race top 15 | starboard | +0.15 ± 0.22 | 1.3 deg higher ± 0.5 | +0.01 ± 0.16 | +4 | 4:48, 2 tacks |
| Downwind | race top 15 | port | +0.26 ± 0.03 | 4.6 deg higher ± 1.2 | -0.24 ± 0.08 | -74 | 5:09, 3 tacks |
| Downwind | overall top 15 | starboard | +0.18 ± 0.12 | 3.2 deg higher ± 0.7 | -0.11 ± 0.08 | -44 | 6:35, 3 tacks |
| Downwind | overall top 15 | port | +0.22 ± 0.06 | 4.7 deg higher ± 0.7 | -0.24 ± 0.12 | -90 | 6:09, 3 tacks |

- **Upwind:** no clear difference between tacks. Port was about 0.1 m/s behind starboard, about 1.3 standard errors.
- **Downwind:** on port the boat sailed faster and higher than the top boats, and made less progress downwind. That rests on 3 tacks, so it is a question for the crew. The two tacks cannot be told apart.
- Metres are gains and losses in straight sailing only. They SHALL be reconciled with T23 and R03 before being added to anything.

## How far a named tack can be trusted

The first setting, 2 standard errors, named a weaker tack for 24 boat comparisons upwind. Shuffling the port and starboard labels between each boat's tacks gave nearly the same rate, so that setting mostly found noise.

| Standard errors required | Named, real labels | Named, shuffled labels |
|---:|---:|---:|
| 2 | 18.3% | 14.1% |
| 2.5 | 10.7% | 8.6% |
| 3 | 6.1% | 6.3% |
| 3.5 (chosen) | 4.6% (6 comparisons) | 4.0% |

Even at the chosen setting, real labels name a tack about as often as chance. One race does not show that any particular boat has a weaker tack. The page says so. The threshold was picked on this same race.

## Checks

- Unit tests: a boat made 0.4 m/s slow on port is found and measured within 0.01 m/s; an even boat, and gusts shared by all boats, name no tack; gaps and maneuvers are excluded; too little sailing is unknown.
- Two Race 1 runs were byte-identical, about 11 s each. T21 output is unchanged apart from provenance after its boat loop was shared with this module.

## Limits

- One wind direction per leg. A shift changes the plain per-leg figures; the same-minute comparison is less affected.
- Boats far apart can have different wind and current in the same minute.
- Few tacks per boat, above all downwind, where most boats are unknown.

## Owner must review

1. Downwind on port, does "faster but higher than the top boats" match what you remember?
2. Is one race of tacks enough to show at all, or should the comparison wait for several races (T33)?
