# T26 - Race 1, the gate start

Private engineering evidence. Status: **implemented; owner review pending**. Nobody has checked these starts by hand.

## Method

`coach/start.py`, thresholds in `config/start-defaults.json`.

1. Start time is the T09 crossing behind the gate boat's GPS track, timed from the estimated gate opening. It is not official.
2. Place on the gate is the distance behind the gate boat's GPS, which is not the gap to its stern.
3. Crossing speed is over 10 s centred on the crossing, compared with the boat's own clear sailing on that tack on leg 1.
4. Neighbours are boats that started within 15 s either side. The gain is metres upwind on the estimated wind, from when both had started, and needs at least three neighbours.
5. The gap to the leader is upwind, among boats that had started by then.

## Race 1

| Middle boat | USA 9252 | Race top 15 | Overall top 15 | Fleet |
|---|---:|---:|---:|---:|
| Started after opening | 40 s (13 of 83) | 87 s | 108 s | 104 s |
| Behind the gate boat's GPS | 5 m | 10 m | 13 m | 24 m |
| Crossing speed, share of own settled speed | 90% | 94% | 96% | 95% |
| Gained on neighbours, 60 s | +15 m | +11 m | +9 m | 0 m |
| Gained on neighbours, 120 s | +30 m | +29 m | +23 m | -1 m |
| Behind the leader, 120 s | 47 m | 37 m | 32 m | 67 m |
| First tack after starting | 9:22 | 7:10 | 3:42 | 3:42 |

- **A good start against the boats nearby.** It gained on all 9 neighbours at 60 and 120 s, 6th and 7th best of the 79 boats that could be compared.
- It crossed a little slower against its own settled speed than the top boats did.
- Boats that finish well also start well, so the top columns do not show that the start caused the result.

## Checks

- Order and distance behind the gate boat were worked out again from the gate file: no differences in 83 boats.
- The fleet's middle gain is about zero, as it should be.
- Two runs were byte-identical (`e751e5fac3f3...`).

## Limits

- 83 boats have a start time. The boat thought to have led the gate open is left out, and four others had no single clear crossing.
- Four boats started with fewer than three others near them, so they have no gain.
- T26 also asks for the gap to the leader at the moment of starting. That is not included; the first gap is at 30 s.
- Whether starting early or late paid needs more races.

## Owner must review

1. Is 15 s either side the right idea of "boats that started near us"?
2. Does the 12:12:42 UTC start look right on the track?
