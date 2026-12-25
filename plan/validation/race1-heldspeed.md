# T31 - Race 1, holding speed through the leg

Private engineering evidence for question 18. Status: **implemented; not connected to the pipeline or page; owner review pending**. Nobody has checked these figures by hand.

## Method

`coach/heldspeed.py`, thresholds in `config/heldspeed-defaults.json`. Clear sailing comes from T21/T10b, as in T22.

1. **Thirds.** Each beat and run is cut into three equal distances up or down the estimated wind, the same for every boat.
2. **Like with like.** Clear sailing is cut into fixed half minutes. A half minute is compared only with a rival on the same tack, in the same half minute and the same third.
3. **Same rivals early and late.** A rival counts only with at least 60 s matched in both the first and last third. The fade is the change in the difference from early to late, middle value over at least 3 rivals. A wind change they shared, or a change of company, does not count.
4. **Two measures.** Ground speed, and progress up or down the wind.
5. **Naming a fade.** At least 0.1 m/s and 3.5 times its uncertainty, which comes from how much the boat's own half minutes scatter.
6. **Best speed held** for 10, 20, 30 and 60 s. Every fix gap used must be no longer than a third of that time, and supported. Turns are not excluded.

## USA 9252: change from early to late

Minus means it lost ground to the same boats.

| Leg | Against | Boats | Speed, m/s | Progress, m/s |
|---|---|---:|---:|---:|
| 1 beat | fleet | 39 | +0.05 ± 0.09 | -0.16 ± 0.05 |
| | race top 15 | 6 | -0.10 ± 0.09 | -0.14 ± 0.05 |
| | overall top 15 | 5 | +0.08 ± 0.09 | -0.15 ± 0.04 (named) |
| 3 run | any | 1 | unknown | unknown |
| 4 beat | fleet | 29 | +0.22 ± 0.09 | +0.06 ± 0.04 |
| | race top 15 | 11 | +0.13 ± 0.09 | +0.13 ± 0.06 |
| | overall top 15 | 10 | +0.16 ± 0.12 | +0.14 ± 0.06 |
| 5 run | fleet | 12 | -0.01 ± 0.14 | -0.26 ± 0.13 |
| | race top 15 | 6 | -0.09 ± 0.15 | -0.31 ± 0.14 |
| | overall top 15 | 7 | -0.30 ± 0.15 | -0.36 ± 0.16 |

- **No clear loss of speed on any leg that could be compared.**
- **Leg 1:** speed held, but progress upwind slipped by about 0.15 m/s. It is named only against the overall top 15, and not at other settings, so treat it as a hint.
- **Leg 4:** if anything, stronger late than early.
- **Leg 5:** progress downwind slipped by 0.26 to 0.36 m/s against every group. That is about twice its uncertainty: a question for the crew, not a finding. T25 has the boat losing two places late on this run.
- **Leg 3:** unknown. Only one boat was alongside on the same gybe both early and late.
- **Legs 2 and 6:** too short, and one-sided.

Leg 5 own speed fell from 7.3 to 6.9 m/s, and the race top 15 stayed near 7.0. Those plain figures mix boats in different wind.

## USA 9252: best speed held

m/s, with place among boats that could be measured (79 to 81).

| Leg | 10 s | 20 s | 30 s | 60 s | Race top 15 middle, 10 / 60 s |
|---|---:|---:|---:|---:|---:|
| 1 beat | 4.14 (60) | 4.08 (38) | 4.07 (27) | 4.00 (17) | 4.26 / 4.09 |
| 2 reach | 6.15 (14) | - | - | - | 6.16 / - |
| 3 run | 7.58 (17) | 7.49 (13) | 7.40 (11) | 7.33 (9) | 7.65 / 7.29 |
| 4 beat | 4.75 (18) | 4.70 (12) | 4.67 (8) | 4.23 (32) | 4.64 / 4.33 |
| 5 run | 7.82 (7) | 7.76 (3) | 7.69 (3) | 7.47 (4) | 7.73 / 7.28 |
| 6 reach | 6.12 (16) | 5.93 (14) | 5.69 (13) | - | 5.80 / - |

On leg 5 the boat was among the fastest in the fleet for 20 to 60 s. Fast is not the same as good progress: T22 found it sailing higher than the top boats downwind.

## How far a named fade can be trusted

Each boat's half minutes were rotated in time, taking their rivals with them, so any real early-to-late pattern is broken up.

| Uncertainties required | Beats, speed: real / rotated | Beats, progress | Runs, speed | Runs, progress |
|---:|---:|---:|---:|---:|
| 2 | 37% / 29% | 31% / 27% | 37% / 19% | 21% / 16% |
| 2.5 | 24% / 18% | 21% / 16% | 26% / 10% | 16% / 9% |
| 3 | 15% / 9% | 13% / 9% | 22% / 5% | 8% / 6% |
| 3.5 (chosen) | 10% / 7% | 5% / 5% | 18% / 4% | 6% / 4% |

Against the whole fleet. At the first setting, 2, most names on beats were noise, so it was raised to 3.5, as in T22. Speed on runs is the only one well above chance. The threshold was picked on this same race.

**The top boats are a biased yardstick.** They were chosen by their result, so others tend to look as if they faded. On leg 4 the middle boat "faded" 0.22 m/s against the race top 15 and 0.00 against the fleet. Use the fleet figure first.

## Coverage

Compared with the fleet: 80 of 81 boats on leg 1, 68 of 80 on leg 3, 81 of 81 on leg 4, 73 of 80 on leg 5. With the race top 15: 74, 22, 48 and 21.

## Checks

- **Second method**, from the raw files with separate code: 20 s straight-line speeds every 5 s, compared at the same instant. Leg 1 fleet: +0.05 speed, -0.10 progress. Leg 4: +0.21, +0.08. Leg 5 progress: -0.35. Same direction every time for progress.
- **They disagree on leg 5 speed against the fleet:** -0.01 here, -0.29 by the second method, which used 15 boats, not 12. So "held speed on leg 5" is not established.
- Best held speeds recomputed as straight-line distance each second: within 0.02 m/s on legs 1, 3, 4 and 5, and within 0.14 m/s on the curved short legs.
- **Sensitivity**, one setting at a time (60 s blocks; 30 or 120 s matched): progress stayed negative on legs 1 and 5 and positive on leg 4 in every comparison. With 60 s blocks, leg 4 is named as a gain against both top-15 groups and leg 1 is no longer named.
- Two runs were byte-identical (`77ce7ed1b2dd...`). Unit tests cover a dying breeze shared by all, a known fade, a change of company, other tack or stage, gaps, sparse fixes, and a brute-force check of best speed.

## Cannot be answered

- Why speed changed: tiredness, trim and waves are not known.
- A gust or shift that reached only one side of the course.
- Runs for most boats against the top 15: too few were on the same gybe nearby.
- T31 also asks for "speed spread". It is not built.

## Owner must review

1. Leg 5: did you sail higher, or lose the breeze, in the last third of the run?
2. Is the last third of a leg the right test, or do you think of fading differently?
