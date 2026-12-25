# T11c, first check - Race 1, do the wind stations agree?

Private engineering evidence. Status: **implemented and on the results page; owner review pending**. T11c itself, a full fleet wind graph, is not built.

## Method

`coach/windcheck.py`, thresholds in `config/windcheck-defaults.json`. For each beat with a supported wind shift ([T21](race1-tacks.md)), a straight line gives how far the fleet's estimate turned. The same is done for each wind station's reports over the same minutes. The estimate is called backed when at least half the stations turned the same way by at least half as much. The check never changes the estimate.

## Race 1, leg 4

The fleet's estimate turned 7.8 degrees left. **Not backed: 1 of 5 stations turned that way.**

| Station | Reports | Turned (plus is right) |
|---|---:|---:|
| Chimet (offshore) | 6 | +1.0 |
| Cambermet | 6 | +6.3 |
| Emsmet | 6 | +2.6 |
| Sotonmet | 6 | +8.7 |
| Bramblemet | 6 | -4.0 |

- **Headers and lifts on leg 4 are therefore doubtful**, and so is the "slow drift" in [race1-shifts.md](race1-shifts.md).
- One-off look at the tide: in both archived tide models, the cell nearest the course changed towards the right of someone facing upwind during the race. That should nudge the fleet's estimate slightly right, not left. So modeled tide does not explain it either. The nearest cells are 0.9 km and 2.9 km away, and the models were not measured here.
- Not known: whether the wind really did turn left on the course, or the estimate drifted because of where or how boats were sailing.

## Limits

- Six reports per station is few, and Bramblemet passes the half-as-much rule only narrowly.
- Station times assume the archive clocks are British Summer Time, which has not been independently confirmed.
