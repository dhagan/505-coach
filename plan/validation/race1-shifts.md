# T27 - Race 1, answering the wind shifts

Private engineering evidence. Status: **implemented, not yet on the results page; owner review pending**. Nobody has checked these by hand. It builds on the headers and lifts in [race1-tacks.md](race1-tacks.md).

## Method

`coach/shifts.py`, thresholds in `config/shifts-defaults.json`. Only beats whose wind shift T21 supports are used.

1. Wind pattern: a straight line through the fleet's wind estimate. It is called a drift when it moves at least 4 degrees and the line explains at least 80% of the change.
2. Wait: from the first header on a tack until that tack ended, for tacks with at least 15 s of header. It is recorded whether the boat tacked while still headed, the header ended first, or the boat reached the mark.
3. Each change of tack: whether the new tack began on a lift, a header or average wind.

## Race 1

- **Leg 4 was one slow drift, not a set of shifts.** The wind estimate moved about 8 degrees left in 28 minutes. The line explains 94% of the change, leaving wiggles of about 0.6 degrees.
- Leg 1 has no supported shift, so it has no result.

| Leg 4 | USA 9252 | Race top 15 | Overall top 15 | Fleet |
|---|---:|---:|---:|---:|
| Share of time on a header | 20% | 23% | 23% | 23% |
| Tacks that began on a lift | 2 of 7 | 5 of 64 | 5 of 70 | 46 of 372 |
| Tacks that began on a header | 1 of 7 | 9 of 64 | 15 of 70 | 81 of 372 |
| Middle wait before tacking off a header | - | 164 s (6 cases) | 75 s (8) | 111 s (51) |

- USA 9252 met three headers. It tacked off the first after 4:11, of which 2:12 was headed, and off the second after 1:00. Both times the next tack began on a lift. The third ran to the mark.
- **Sooner or later than the top boats cannot be answered from this race.** There are too few cases, and the race top 15's middle wait goes from 164 s to 251 s when the shortest header counted goes from 15 s to 60 s.

## Checks

- Two runs were byte-identical (`fd169f6ea5b5...`).

## Limits

- Headers are judged against each boat's average wind over the whole beat, which nobody afloat could have known.
- The estimate comes from courses over the ground, so a change in the tide would look the same as a wind drift.
- T11c, the separate wind graph, is not built.

## Owner must review

1. Did leg 4 feel like a slow shift to the left?
2. Is time from the first header to the tack the right measure of a slow reaction?
