# Question 24 - Race 1, going into and out of each mark

Private engineering evidence. Status: **implemented; not connected to the pipeline or page; owner review pending**. Nobody has checked these roundings by hand.

## Method

`coach/roundings.py`, thresholds in `config/roundings-defaults.json`. Roundings come from T10b. Mark 1 and Mark 1A are one rounding when passed within 30 s.

1. **Speeds.** In: mean over the 9 s before the turn. Slowest: lowest mean over any 6 s. Out: mean over the 15 s after the turn.
2. **Benchmark.** A boat that keeps its own progress all the way to the mark, turns on the spot, and leaves at its own later progress. Progress is measured over up to 30 s (at least 15 s) of clear sailing on each side.
3. **Direction of progress.** Up or down the estimated wind on beats and runs, along the leg elsewhere. The stretch from Mark 1 to 1A is allowed the fleet's middle speed there, 5.3 m/s.
4. **Loss.** Actual time minus benchmark time, in seconds, and the same in metres. Split into going in, between marks, and coming out.
5. **Width.** Metres from the mark when level with it, going in and coming out, up to 60 m.

Every real rounding loses something. Compare with other boats, not with zero.

## Not counting twice

`coach/turncost.py` leaves out every tack and gybe inside a rounding; this module counts them. On Race 1 the two share no turn, and none of their measured time windows overlap. Losses may be listed side by side. They SHALL be reconciled in R03 before being added to straight-line differences, because the benchmarks use the same straight sailing.

## USA 9252

| Rounding | Turns inside | Speed in / slowest / out, m/s | Race top 15 middle | Lost | Race top 15 | Overall top 15 | Fleet | Place |
|---|---|---|---|---:|---:|---:|---:|---:|
| Mark 1 + 1A | tack | 3.8 / 1.8 / 5.6 | 3.3 / 2.4 / 5.4 | 8.5 s, 29 m | 9.6 s | 10.4 s | 14.0 s | 5 of 40 |
| Gate 3, mark 3S | gybe and tack | 5.0 / 1.9 / 3.2 | 4.6 / 2.4 / 3.2 | 13.9 s, 28 m | 10.6 s | 9.8 s | 10.6 s | 38 of 53 |
| Change 2 | none | 4.0 / 3.8 / 5.5 | 4.1 / 3.6 / 5.2 | 12.8 s, 60 m | 12.8 s | 13.1 s | 14.8 s | 11 of 48 |
| Mark 4 | none | 4.1 / 3.5 / 4.9 | 5.5 / 3.8 / 5.2 | 8.2 s, 43 m | 8.9 s | 9.1 s | 9.0 s | 23 of 57 |

The top-15 middles use the boats that could be measured: 7, 11, 13 and 11 for the race, 5, 8, 12 and 10 overall. USA 9252 is one of the race top 15.

- **Three of the four roundings cost about the same as the top boats', or less.** Mark 1 + 1A was among the best measured.
- **Gate 3 cost about 3 s more than usual.** Nearly all of it was after the mark. The boat tacked straight away, and a tack costs about 4 s by itself (T23), so the quick tack may explain it. Only 3 boats did the same, with a middle of 13.9 s. Whether the tack was right is not judged.
- **Mark 4: slowest-but-two into the turn among the race top 15**, at 4.1 m/s against 5.5. The rounding still cost no more than usual.
- Width in and out: 7 and 9 m; 19 and 7 m; 17 and 17 m; 9 and 5 m. Wide in and tight out at the gate and Mark 4. At windward marks a small figure both ways is better.

## How good is one number?

The benchmark tested on 20 s of plain straight sailing, where the answer should be zero, missed by 1.4 s upwind (3,182 samples) and 1.5 s downwind (1,429). One windward or gate rounding is therefore known to about **2 s**. Mark 4 has no figure, because leg 6 is too short to test. The 3 s at Gate 3 is about 1.6 times that, so it is a hint.

## Coverage

323 roundings: 198 measured, 125 unknown.

| Why unknown | Count |
|---|---:|
| Another turn too close before | 66 |
| Another turn, or the end of the leg, too close after | 28 |
| Already past the mark before turning, or not clear of it after | 16 |
| GPS missing near the mark | 11 |
| No continuous track through the mark | 4 |

Boats that turn close to a mark are the ones left out, so the fleet figures lean towards simple approaches. All ten Change 2 roundings with a tack inside are unknown, as are the few boats that rounded Mark 1 and 1A more than 30 s apart.

## Checks

- **Second method**, from the raw files with separate code: time between fixed distances before and after the mark (40 to 100 m) against own progress.

| | Boats | Agreement in order | USA 9252, first / second | Its place, first / second |
|---|---:|---:|---|---|
| Mark 1 + 1A | 40 | 0.73 | 8.5 / 9.5 s | 5 / 5 |
| Gate 3 | 53 | 0.62 | 13.9 / 14.7 s | 38 / 38 |
| Change 2 | 47 | 0.82 | 12.8 / 11.9 s | 11 of 48 / 8 of 47 |
| Mark 4 | 57 | 0.90 | 8.2 / 8.4 s | 23 / 28 |

- At Gate 3 the second method gives the race top 15 a middle of 7.3 s, not 10.6 s. The gate gap could be 3 to 7 s; its size is uncertain, its direction is not.
- Speeds recomputed the same way agreed within 0.02 m/s; widths within 4 m.
- **Sensitivity**, one setting at a time: 6 or 12 s before, 12 or 21 s after, benchmark 20 or 45 s, minimum benchmark 10 s. USA 9252 stayed 3 to 8 at Mark 1, 38 to 42 at Gate 3, 10 to 14 at Change 2 and 20 to 27 at Mark 4. With 21 s after the turn, Mark 4 cannot be measured for USA 9252 because leg 6 ends too soon; 15 s was chosen for that reason.
- Two runs were byte-identical (`b923963d0fd8...`). Unit tests cover a perfect turn, a known stop, sailing past the mark, two marks together, gaps, widths, and no overlap with `turncost`.

## Cannot be answered

- Why a boat was slow: traffic, rights, sail handling and wind at the mark are not known.
- Slow sailing all the way in or out: it lowers the boat's own benchmark and does not show as a loss.
- Fine differences in width. Two trackers are involved and Change 2 has a single recorded position, so a boat length or two means little.
- Which gate mark was better (question 21).

## Owner must review

1. Mark 4, 13:13:52 UTC: did the kite come down early?
2. Gate 3, 12:41:10 UTC: was the tack straight after the mark planned?
3. Are 9 s before and 15 s after the right span for a 505?
