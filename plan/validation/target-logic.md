# Why the targets were hard, and a better way

2 January 2027 (Tokyo). Ten Hayling races, over the ground. Top ten finishers, averaged a minute at a time: 2,200 minutes downwind. Worked out in scratch code, **not in the product**. The owner has a mock and has not agreed it.

## What was read

- Hayling VPP `v1.1` (`0d64024`), the latest target work: `fleet_target_polar.py`, `target_card.py`, `target_story.py`, the 8 December handoff. No PDF of targets is in any branch, and none turned up in Drive or a first look through Gmail. The cards are SVG.
- SAP Sailing Analytics, open source: estimates wind from maneuvers, as a low-confidence fallback.
- `wouter-v75/smartsailinganalytics` pull 4: GPS gives wind direction by geometry. It does not give wind speed.
- `csakos1/sailing-assistant` pull 7: 90th percentile cells, like ours, but with a wind sensor on the boat.
- Masuyama and Ogihara 2020, 470: from search extracts only. The 2026 Journal of Sailing Technology Nacra 17 paper could not be opened.

## What is wrong with the card

| Fault | Evidence |
|---|---|
| Downwind there are two gears, and one curve mixes them | Soaking is about 152° at 5.4 kn. Planing is about 132° at 9.8 kn. The card says 159° to 166° at 8 to 11 kn in 9 to 15 kn of wind |
| It points where nobody sailed | Of 194 leader minutes at 160° or deeper, 13 were over 10 kn |
| It takes the best tenth of 3-second readings, then the best VMG on that curve | Leaders' leg VMG was 2.2 kn under the card downwind and 0.4 kn under it upwind, on average |
| Chimet is a poor yardstick | At 12.4 to 12.7 kn there, leaders' run VMG went from 4.8 to 8.5 kn |

## What foretells a run better

Each race left out in turn. Typical miss in the leaders' average speed on a run:

| Foretold from | Miss |
|---|---|
| One number for all | 2.5 kn |
| Chimet wind | 2.3 kn |
| Leaders' speed on the beat before | 1.4 kn |
| The other run of the same race | 1.1 kn |

Beat speed beats Chimet by 0.1 to 1.5 kn (95%, races resampled). Only ten races.

## What can't be measured

**The best angle.** Comparing boats in the same minute, leg and tack, higher always looks better upwind and deeper always looks better downwind, with no best point. Speed rises about 0.02 to 0.07 kn a degree upwind, and a true best needs about 0.14. A boat that looks higher may just be in a lift. So use the angle the leaders sailed, and do not say what 2° more would gain (question P2).

**Plane or soak.** In the same minute, leg and gybe, leaders planing made 0.5 kn more VMG than leaders soaking (0.1 to 1.2, 45 minutes, 6 races). Boats planing may have had more pressure, so this is a best guess.

## Suggested, not agreed

1. Main target: what the race's own top ten sailed, in the same minutes.
2. The card: by your own speed on the beat, not by Chimet wind.
3. Downwind: two gears, each with its own angle and speed.
4. One-minute averages. Show the middle and the best quarter, not the best tenth of seconds.
5. Angle from the leaders. Drop the "2° higher gains" answer.
