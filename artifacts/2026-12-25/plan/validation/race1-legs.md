# T10a - Race 1 leg boundaries and event graph

Private engineering evidence. Status: **done; accepted by the owner on 2026-12-24** on the evidence below. No boundary-by-boundary review notes were supplied, and generated graphs still say `unreviewed`. Every boundary is a geometric candidate, not an official rounding.

## Method

`coach/legs.py`, thresholds in `config/legs-defaults.json`:

1. Read the ordered route and whole-race mark tracks from the pinned original course file (Git blob checked). Course: Start, Mark 1, Mark 1A, Gate 3, Change 2, Mark 4, Finish; six legs. Change 2 is a viewer-declared static mark with one observation, held for the race.
2. Start: the provisional T09 moving-gate crossing. Boats without exactly one crossing keep an unresolved start.
3. Single marks: closest approach within 60 m, computed on supported edges only; minima within 60 s are one passage, timed at the closest. An earlier minimum of the same passage is used only when the closest would break the course order. An approach cut off by a gap is not a passage.
4. Gate and finish: crossing of the moving two-mark line in the direction away from the previous control, with 15 m endpoint tolerance. At the gate only, a rounding within 15 m of one mark that never reaches the line is accepted and labelled `close_mark_approach`.
5. Drop passes before 0.6 or after 1.75 of the fleet's middle time to that mark (from the gate opening, 10 boats or more). Then choose the longest chain in course order. Ties go to the closest passes, then the earliest marks of the course, then the earliest times. A missed mark stays unresolved and cannot borrow a later lap's passage.
6. A lone passage with no approach at either neighbour is `isolated`, which keeps retired boats drifting over a line from reading as finishers.

The output graph links course, boats, boundary events and legs. Events carry UTC, sampling bracket, source IDs and original ordinals; unresolved ones carry a reason. `--explain "USA 9252"` prints a readable account. Legs are named by marks; no wind direction is implied.

## Cross-check against viewer splits

The detector never reads the split tables; `coach/split_check.py` compares afterwards. Splits are UNOFFICIAL output from the same trackers, so agreement supports the geometry but is not ground truth. Difference is detected minus split, in seconds.

| Control | Compared | Median | 95th pct (abs) | Max (abs) | Split only | Detected only |
|---|---:|---:|---:|---:|---|---|
| Mark 1 | 85 | +1.29 | 3.52 | 6.14 | - | - |
| Mark 1A | 83 | +0.52 | 1.67 | 2.53 | AUS 9263, BEL 9163 | - |
| Gate 3 | 82 | -2.23 | 6.18 | 10.55 | GBR 8881 | - |
| Change 2 | 81 | +2.12 | 4.77 | 21.08 | - | - |
| Mark 4 | 80 | +2.90 | 4.77 | 6.81 | GER 9281 | - |
| Finish | 81 | +2.94 | 4.07 | 4.39 | - | GBR 8793 |

492 comparisons; two differ by more than 10 s. Known disagreements:

- GBR 8749 at Change 2 (21 s): lingered within 15 m of the mark for about 30 s; closest approach and split pick different moments.
- GBR 8793 at Gate 3 (10.6 s): line crossing precedes the viewer's time; it then retired, and its later finish-line crossing is `isolated`.
- AUS 9263 and BEL 9163 at Mark 1A, GER 9281 at Mark 4: unsupported data at the mark; correctly unresolved.
- GBR 8881 at Gate 3: observed more than 300 m from both gate marks at the split time; the split appears wrong.
- GBR 9236 and USA 9179 at Gate 3: retired boats that crossed it within minutes of the start; dropped since 2026-12-24.
- Gate times run about 2 s early because the line is crossed before the boat rounds the mark.

## USA 9252

All seven boundaries found, none ambiguous, all six legs 100% supported. Split differences: +0.9, +0.4, -7.5, +0.6, +3.2, +2.9 s.

Preliminary elapsed-time comparison with the other boats in the published Race 1 top 15 (those with a resolved leg). Not the T13 comparable-progress analysis, and not a cause:

| Leg | USA 9252 (s) | vs median (s) | vs best (s) | Peers |
|---|---:|---:|---:|---:|
| 1 Start to Mark 1 | 1167.6 | +39.8 | +164.1 | 12 |
| 2 Mark 1 to 1A | 15.5 | -0.1 | +1.6 | 13 |
| 3 Mark 1A to Gate 3 | 527.1 | +21.0 | +34.8 | 13 |
| 4 Gate 3 to Change 2 | 1331.1 | +44.3 | +93.3 | 14 |
| 5 Change 2 to Mark 4 | 633.6 | +20.9 | +41.0 | 14 |
| 6 Mark 4 to Finish | 34.7 | -2.2 | +1.4 | 14 |

Leg 1 uses each boat's own provisional gate crossing, so gate-start timing affects it.

## Reproduce privately

```sh
git -C <hayling-vpp> cat-file blob <commit>:tractrac/data/WC-Hayling-2026/race1-course-with-splits/course.json > .private/course-r1-original.json
python -m coach.legs .private/fleet_inventory.json <race1-fleet> .private/course-r1-original.json .private/legs.json --explain "USA 9252"
python -m coach.split_check .private/legs.json .private/splits/0{1,2,3,4,5,6}.csv
```

Read the course file from Git, not a Windows checkout: line-ending conversion changes its hash.

## Open

- No manual fleet-sample review recorded; the split cross-check is the fleet evidence.
- Thresholds were chosen on Race 1; see [all ten races](all-races.md) for the others.
