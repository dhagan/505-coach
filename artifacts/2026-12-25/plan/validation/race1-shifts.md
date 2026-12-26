# T27 - Race 1, answering the wind shifts

Private engineering evidence. Status: **implemented, with a partial answer to question 11 on the results page; owner review pending**. Nobody has checked these by hand. It builds on the headers and lifts in [race1-tacks.md](race1-tacks.md).

**Doubt added 2026-12-24:** only 1 of 5 wind stations turned the same way as the leg 4 drift. See [race1-windcheck.md](race1-windcheck.md).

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

## Early leg 4, before the first tack

T25 found USA 9252 losing three places between 12:41:12 and 12:43:50 UTC, before its first tack at 12:46:12. This is a one-off private look at that stretch, not part of `coach/shifts.py`.

- **Most top boats did not tack then either.** 5 of the race top 15 made their first tack in that window. The middle top boat's first tack came 5:24 after rounding, against 5:00 for USA 9252.
- **The places were lost by small margins.** Measured straight upwind, the boats that newly got ahead before the first tack were GBR 9093, which left on the other tack, and GBR 9104. Each was 20 m or less ahead, and both swapped back and forth when the wind drift was allowed for. The count of three depends on how "ahead" is measured.
- **USA 9252 sailed lower at the same speed.** From 12:41:30 to 12:43:50 it was compared with the 10 other race top 15 boats on port. Speed was the same (3.67 m/s), its course was about 5 degrees further from the wind, and it made 2.19 m/s upwind against 2.41. Over 140 s that is about 30 m. It ranked 9th of 11.
- This does not say why. Bad air, tide, where boats left the gate and a different wind out there would all look like this.

## Checks

- Two runs were byte-identical (`fd169f6ea5b5...`).

## Limits

- Headers are judged against each boat's average wind over the whole beat, which nobody afloat could have known.
- The estimate comes from courses over the ground, so a change in the tide would look the same as a wind drift.
- T11c, the separate wind graph, is not built.

## Owner must review

1. Did leg 4 feel like a slow shift to the left?
2. Is time from the first header to the tack the right measure of a slow reaction?
