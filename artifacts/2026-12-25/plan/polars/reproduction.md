# Reproducing the Hayling v1.1 target cards

2026-12-25. What came out when the owner's method was rebuilt in 505 Coach and compared, field by field, with the committed cards: angle, speed, VMG, tack and gybe angle, the 1° to 3° trade-offs, the pays lines, warnings, counts and the angle tables. Derived figures only.

## Two versions, one switch

| | Reference | File | Used for |
|---|---|---|---|
| Over the ground, tide included | `fleet-target-card-event`, `-raceN` | `targets.json` | The debrief, P1 to P4 |
| Through the water, tide model removed | `fleet-target-card-current-event`, `-raceN` | `targets-water.json` | The separate printable card only |

The tide switch is off unless asked for. The debrief refuses tide-corrected targets.

## Matches

- **The method matches.** Given the same track steps, our code gives the same numbers for all nine races and the event: 4,491 fields over the ground and 4,552 through the water, none different, largest gap under 0.0000000001.
- **The wind matches.** Given the same track steps, every two-minute window has the same fleet wind, and the same windows fall back to the station.
- **The tide matches.** Same flow at every step.

Nothing was tuned to get there.

## Differences on our own inputs

The product uses 505 Coach's own legs and turns, so the steps going in are not the same: 77,841 in the Hayling cards, 87,633 here, 65,873 in both. Each cell is angle, speed, VMG.

| Event | Ground: Hayling | Ground: ours | Water: Hayling | Water: ours |
|---|---|---|---|---|
| 9 kn upwind | 44.0° 6.28 4.52 | 44.0° 6.31 4.54 | 45.0° 6.21 4.39 | 45.0° 6.24 4.41 |
| 12 kn upwind | 45.5° 6.80 4.77 | 45.5° 6.82 4.78 | 46.0° 6.77 4.71 | 45.5° 6.77 4.75 |
| 15 kn upwind | 47.5° 7.10 4.79 | 47.0° 7.04 4.79 | 47.5° 7.12 4.80 | 47.0° 6.98 4.76 |
| 18 kn upwind | 49.5° 7.77 5.05 | 50.0° 7.82 5.03 | 48.5° 7.93 5.25 | 48.5° 7.96 5.28 |
| 9 kn downwind | 157.0° 7.32 6.72 | 159.5° 7.91 7.30 | 159.0° 7.54 7.03 | 163.0° 8.12 7.70 |
| 12 kn downwind | 157.0° 9.06 8.33 | 159.0° 9.15 8.52 | 157.5° 9.14 8.44 | 160.5° 9.17 8.64 |
| 15 kn downwind | 164.5° 11.16 10.67 | 166.0° 11.20 10.82 | 163.0° 11.02 10.46 | 164.0° 11.20 10.72 |
| 18 kn downwind | 149.0° 14.32 12.29 | 149.0° 14.37 12.32 | 147.0° 14.08 11.79 | 147.0° 14.15 11.82 |

- **Upwind:** within 0.5° and 0.15 kn everywhere. **Downwind:** within 4° and 0.6 kn, worst at 9 kn. The downwind curve is nearly flat there, so a small change in speed moves the best angle a lot.
- **Single races:** the middle difference is 1° or less and 0.1 kn or less. The worst is Race 2 downwind in 9 kn: 22° to 24° on port and about 2 kn on starboard, on very little sailing.
- **Fleet wind:** the race's fleet-minus-station figure is within 0.1° in every race.
- **Pays lines:** the same direction on 67 of 70 tacks over the ground and 68 of 70 through the water.
- **Targets on one side only:** Race 4 downwind port in 15 kn over the ground (Hayling only); Race 5 downwind starboard in 9 kn through the water (ours only).
- **Warnings:** the event warnings are the same. Over the ground, ours adds a port/starboard gap warning in Race 2 at 15 kn and Race 3 at 12 kn.

## Why the steps differ

| Reason | Steps only in ours | Steps only in Hayling |
|---|---|---|
| Hayling could not place that leg's marks, so it dropped the leg | 19,560 | |
| Turn windows: each project cuts out more or less round a turn | 493 | 6,095 |
| Leg 1 before the first turn, when boats are getting up to speed | 296 | 3,309 |
| Our start for that boat was not found, so its first-leg turns are not known | | 1,382 |
| A different boat in the top 10 | 2,687 | 3,169 |
| Other | 712 | 1 |

- **Extra legs move the numbers most.** On the shared steps alone, ours and Hayling agree within 0.5° and 0.04 kn. Adding back the legs is what moves 9 kn downwind.
- **Top 10:** one boat differs in Race 4 and two in Race 8. Hayling took the race viewer's order; we take our GPS finish order where no result is published. This moves the event by 2° at most downwind, and by 0.05 kn upwind.
- **Track cleaning** made no difference to speed on any shared step.

## Top 10 against the two top-15 groups

This comparison was made on the top 10. The owner then chose the top 15, and the card now uses that. Set `leaders` to 10 in `config/targets-defaults.json` to repeat it. Over the ground, the race top 15 is within 0.5° and 0.1 kn upwind, and within 2.5° and 0.2 kn downwind. The overall top 15 is within 1.5° and 0.1 kn upwind, and within 3° and 0.3 kn downwind.

## How well it holds up

Made again without each race, then compared with that race's own best speeds, over the ground: off by about 0.7 kn upwind and 2.6 kn downwind in 12 kn, 0.9 and 3.1 in 15 kn. Upwind the curve beat guessing that angle makes no difference on 3 of 8 tacks, which is the known flat-curve limit. It is why the lead boats' angle is used.

## Where the Hayling notes and code disagree

- The card file says the lead boats' angle is used only when it is more than 2° from the curve's best. The v1.1 code uses it whenever it falls inside the angles sailed. We follow the code.
- The tide-corrected card files still define speed as "GPS speed over ground (tide included)". The numbers are through the water.
- The notes say the upwind curve is never slower bearing away. When no bend fits, the code falls back to a straight line that is not held to that. We kept this as it was.

## Checked again on the final rules

25 December 2026, late. All ten races, live card on the top 15, against the Hayling event card, which is on the top 10.

- **Upwind:** within 1° and 0.17 kn in every wind, both over the ground and through the water.
- **Downwind, 12 to 18 kn:** within 1.5° and 0.21 kn.
- **Downwind, 9 kn:** 4° to 5° deeper and about 0.5 kn faster. This is the one real difference, and most of it comes from legs Hayling had to drop.
- **Set back to the top 10 without Race 6,** our code still gives the figures in the table above, to 0.5° and 0.04 kn. Race 6 moves nothing by more than 0.5° and 0.04 kn.
