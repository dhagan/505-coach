# Results pages - proposed plan

Status: **proposal for the owner**. "Built" means it works on Race 1 now. Everything uses one shared choice of boat, leg and comparison boat, and clicking anything opens that moment on the track.

| Page | The question it answers | Shows | Tasks | State |
|---|---|---|---|---|
| Overview | How did it go? | Result, leg times, biggest gains and losses | T20a, T25 | Part built |
| Start | Did we start well? | Gate position, time after opening, speed, gap at 30, 60 and 120 s, first tack | T26 | Built, review pending |
| Legs | Where did time go? | Time, distance and rank per leg, places gained | T20a, T24, T25 | Built, review pending |
| Track and speed | What happened here? | Map, wind arrows, speed, playback | T20a | Built |
| Tacks and headers | Were we on the right tack? | Track coloured by header and lift, wind line, port and starboard time | T21, T27 | Built, review pending |
| Upwind and downwind speed | Are we slower on one tack? | Speed, angle and progress per tack, against the top 15 | T22, T31 | Built, inside Tacks and headers |
| Maneuvers | What did each tack cost? | Every tack and gybe overlaid, ranked by loss | T10b, T23 | Built, review pending |
| Laylines and top of the cone | Did we overstand? | Layline cone, overstand count and time, left or right entry | T28, T34 | Built, inside Tacks and headers |
| Side of the course | Did we go the right way? | Left and right of the middle, and who gained | T29 | Built, inside Tacks and headers |
| Compare two boats | Where did they beat us? | Gap through the race, split into speed, angle and side | T13a, T30 | Not built |
| Wind and current | What was the wind doing? | Fleet estimate, forecast and tide, each with its source | T11b-d | Data loaded and checked against stations; no page |
| Polar | How fast should we be? | Speed by angle, from this fleet | T12a | Not built |
| Debrief | What do we talk about? | Biggest findings with evidence and questions | T14a, T20c | Not built |

## What SAP Sailing Analytics adds

Read on 2026-12-24 from its public source, [SAP/sailing-analytics](https://github.com/SAP/sailing-analytics) (Apache-2.0): the list of measures (`DetailType.java`), the on-screen text and the screen names. It was not run, and no code was copied.

Already in our plan: leg rank and rank gain, gap to leader and its change, distance sailed, average speed, maneuver loss with separate tack and gybe averages, start distance and speed, polars, and tack-based wind estimation.

**Not in our plan when this was written, possible from GPS.** State checked against the code on 2026-12-24:

| Idea from SAP | What it would tell the crew | Would need | State |
|---|---|---|---|
| Long tack and short tack | Whether you sailed the long tack first | T21 | Built (question 9) |
| Distance from the middle line, signed | One number per leg for how far left or right you went | Adds to T29 | Built (question 8) |
| Wind ladders and advantage line | Rungs across the course at right angles to the wind, showing who is really ahead | T27 | Partly: places are ranked on rungs straight up the wind; the lines are not drawn on the map |
| Best possible leg | Your leg time against a simulated leg: one that knew every shift, and one that only reacted | T12a, T27 | Not built |
| Start-line advantage | Which end or part of the line was better | T26; must be adapted to a gate start | Not built |
| Speed 5 s before the start, and start tack | How you hit the line | Adds to T26 | Partly: speed crossing the gate, not 5 s before it |
| Which side each mark was rounded, and rounding tack | Entry habits at marks | T10b, T34 | Partly: gate mark, side you came in from at the top of each beat, and loss at each rounding |
| Time upwind, downwind and reaching | Whole-race split by type of sailing | T21 | Not built |
| Wind confidence, and sources you can switch off | How far to trust each wind number | T11c | Partly: checked against wind stations; sources cannot be switched off |
| Editing a mark time by hand | Fixing a wrong rounding | T10a | Not built |

**Needs sensors or wind instruments:** heel, pitch, rudder, foiling, rig loads, target boat speed, and wind-speed bins.

The ideas marked not built are not in the task list or specification yet. The owner decides which to add.
