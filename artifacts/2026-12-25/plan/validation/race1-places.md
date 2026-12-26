# T25 - Race 1, places gained and lost

Private engineering evidence. Status: **implemented; owner review pending**. Places are from GPS and are not official.

## Method

`coach/places.py`, thresholds in `config/places-defaults.json`.

1. Place at a mark is the order of GPS times there, among boats with a time. The order at the gate start is not a place, because boats start at different times.
2. Places gained on a leg compare only boats timed at both ends, so a boat with a missing time never looks like a gain or loss.
3. Each leg is cut into ten equal steps: along the estimated wind on beats and runs, along the leg elsewhere. Place inside a leg is the order in which boats first got that far. A step passed while GPS was missing is unknown.
4. Each step also records the fastest boat and every boat's place for that step alone. These are in the data but not on the page.

## Race 1, USA 9252

| At | Place by GPS | Change on the leg | Middle of the race top 15 |
|---|---:|---:|---:|
| Mark 1 | 8 of 85 | none at a gate start | |
| Mark 1A | 6 of 83 | +1 | 0 |
| Gate 3 | 10 of 82 | -3 | 0 |
| Change 2 | 13 of 81 | -3 | +1 |
| Mark 4 | 15 of 80 | -2 | 0 |
| Finish | 15 of 81 | 0 | 0 |

- **Leg 3:** all three places went between 12:33:18 and 12:34:15 UTC. The leg's most costly gybe (about 25 m) was at 12:34:01.
- **Leg 4:** all three went in the first fifth of the beat, before the first tack at 12:46:12.
- **Leg 5:** both places went after 13:10:39, in the last three tenths of the run. That is after the 13:09:01 gybe that cost about 48 m, not during it.
- **The top of leg 4 was not where time went.** Over the last tenth of the beat, about 295 m measured straight upwind, USA 9252 took 135 s against 133 s for the middle of the race top 15, and was 9th fastest of 81.
- These line up in time. They do not prove what caused each loss.

## Checks

- Finish order matched the viewer's table for all 81 boats, and USA 9252's 15th matched its published result.
- Against the viewer's places at the other marks: 68 of 85 identical at Mark 1, 56 of 82 at Gate 3, 76 of 81 at Change 2.
- **Mark 1A and Mark 4 differ more:** 6 of 83 and 32 of 80 identical, mostly one place better here, and up to three. The cause has not been found.
- USA 9252 differs from the viewer by one place at Mark 1, Mark 1A and Gate 3 (viewer: 7th, 7th, 11th) and agrees at Change 2, Mark 4 and the finish.
- 52 boats have a published result one to three places lower than their GPS finish. Boats without a GPS finish are one likely reason; it has not been checked.
- The T34 top-of-beat figures seem to disagree: they have USA 9252 dropping from 10th to 12th inside 300 m of the mark on leg 4. That measure starts a boat's clock when it comes within 300 m, whichever way it still has to go. On leg 4, boats already on the layline took a middle 87 s from there and boats with one or two tacks to make took 140 to 143 s. USA 9252 had two to make and took 128 s. The straight-upwind figure is the fairer comparison.
- Two runs were byte-identical.

## Limits

- The viewer uses the same trackers, so agreement is a cross-check and not proof.
- On a beat, a boat far out to one side can look ahead and still have further to sail. USA 9252's 2nd and 3rd during leg 1, well to the left, should be read that way.

## Owner must review

1. Does losing three places early on leg 4 match what you remember after the gate?
2. What happened around 12:34 on leg 3?
