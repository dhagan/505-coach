# Debrief specification

1. No AI. Deterministic. The words come from templates.
2. Answers go in a summary table, as shown in the [requirements](requirements.md): **Question, Answer, How we know, How sure**.
3. **How sure** is High, Medium, Low, or Not enough data. High: counted or measured straight from full tracks, and well past the measuring error. Medium: just as clear, but it leans on an estimated wind or some boats are missing. Low: everything else.
4. Boat park wording.
5. Hotspots on the track: the places where we gained or lost. On the Tracks and hotspots page: the three biggest on each beat and run, 2 boat lengths or more (*proposed*)
6. The leaders are the race's top ten. Say how many had tracks. *(Was the top 15; owner, 30 December 2026. The full debrief, VMG and targets are still to be changed.)*
7. In general, state gains and losses in boat lengths, not time. One boat length is 5.05 m.
8. These are gate starts.
9. The JSON track event graph stays as it is, readable by a person. The debrief only reads it.
10. JSON for now. No graph database without evidence we need one.
11. Every number traces back to its track points.
12. Original tracks stay untouched and private. Never measure across a GPS gap.
13. GPS only. Speed is over the ground. Say if progress is upwind or toward the mark.
14. A tack or gybe counts from the way in to the way out.
15. Say where the wind came from: measured, modeled or estimated.
16. Same-day debrief.
17. An inverted race is one where five or more of the leaders finished more than ten places below their average. It still gets a debrief, but doesn't count in the final mistakes.

## The short report: how it is worked out

- **Edge.** The stretch between two turns, or between a turn and a mark. Each is judged alone, against the race's top ten in the same minute, on the same leg and tack. At least three of them are needed. `gains.py`, `agree.py`
- **What an edge gained or lost.** Metres made good toward the mark, against the top ten over the same water, in BL. `gains.py`
- **Trend.** Where each leader sailed on average across the leg, left or right, and whether that side paid across the fleet by more than luck. `courseside.py`, `gybes.py`
- **Pressure.** Boats in the same minute on the same tack. More pressure on a side means at least 0.2 kn faster for each 100 BL, on each tack by twice its own doubt, and toward the mark too. `pressure.py`
- **Angle.** A wind shift, or a leg skewed so one tack or gybe is much longer. `shifts.py`, `courseside.py`
- **Current.** The tide model, on beats only. `environment.py`
- **Roundings.** Our loss at a mark against how the top ten rounded the same mark. `roundings.py`
- **Blue line.** Every boat's GPS speed at each place and minute, on each tack, each boat brought to the pace of the three quickest of the top ten by comparing it with the boats close by. The quickest route from where we began is searched for, in water at least two of the top ten sailed on that tack; time outside it counts half as much again. That fades to nothing when we began the leg 200 seconds behind them, because their wind is no longer ours. Not drawn if fewer than four boats sailed there, if the speeds are more than 5% out on leaders left out in turn, or if we were quicker. `route.py`
- **The pages agree.** `agree.py` holds page 3 and the mistakes to the tables, and the report prints DISAGREES if two pages clash.

## Decisions

- Our boat is USA 9252.
- **Limits are in boat lengths, and come from how the regatta's top three sailed:** GER 9251, USA 9262 and GBR 9274. [What they did](validation/top-three-limits.md).
- Say where something happened by turns, such as "last tack before the top mark". No percentages, no clock. *(Owner, 27 December 2026)*
- A late start is 3 boat lengths or more behind the PIN.
- Overstanding counts when it loses 6 boat lengths or more.
- In light wind a gybe counts once each side is held for 10 boat lengths.
- Polar targets come from the top ten finishers in each race. *(Owner, 30 December 2026)*
- Top of the cone is the last 300 m. *Proposed*

## How each question is worked out

*Locked by the owner, 2026-12-25. Change it only when the owner says so.*

**Built**: it gives an answer or says what is missing.

| ID | Question | Measured by | Code | Now | Watch out for |
|---|---|---|---|---|---|
| R1 | Result: place and time behind winner, then place and gap at each mark | Finish place, boat lengths behind the winner with the time in brackets, place and gap at each mark | `places.py` | Built |  |
| R2 | Start | Seconds after the gate opened, order through it, speed as a share of our own settled speed | `start.py` | Built |  |
| R3 | First two minutes | Metres gained on the boats that started beside us after 60 and 120 s | `start.py` | Built |  |
| R4 | First beat | Leg 1 time and places against the group | `legs.py`, `places.py` | Built | Boats start at different times, so place at Mark 1 leads |
| R5 | Top of the cone | Time and places over the last 300 m, and over the last tenth of the beat measured straight upwind | `topcone.py`, `places.py` | Built | The straight-upwind figure decides good or bad |
| R6 | Mark roundings | Seconds lost in and out of each mark | `roundings.py` | Built | One rounding is only good to about 2 s |
| R7 | Upwind | Speed, angle and progress upwind between tacks | `straightline.py` | Built |  |
| R8 | Downwind | Speed, angle and progress downwind between gybes | `straightline.py` | Built | Few gybes in one race |
| R9 | Maneuvers: our tacks and gybes | Number of tacks and gybes, and the usual cost of each | `turncost.py` | Built |  |
| L1 | Did they gate early or late? | Leaders' start times beside ours and the fleet's | `start.py` | Built |  |
| L2 | Which side did they go? | Side of the course on each leg, with their tracks drawn over ours as the how we know | `courseside.py`, `gybes.py` | Built | Tracks are drawn on the Tracks and hotspots page |
| L3 | Where did they make their gains? | The tenth of each leg where the leaders gained most on us | `places.py` | Built |  |
| L4 | How did they play the top of the cone? | Side they came in from, tacks left to make, time and places from 300 m | `topcone.py` | Built |  |
| L5 | How many tacks and gybes did they do? | Tacks and gybes on each leg | `tacks.py`, `gybes.py` | Built |  |
| L6 | Which gate did they take? | Left or right mark of the downwind gate, looking downwind | `gatechoice.py` | Built |  |
| L7 | Did they go the same way on the second beat as the first? | Side of the course on the first beat against the second | `courseside.py` | Built |  |
| C1 | How windy was it, and did it build or drop? | Station wind speed at the start and finish, and the change between | `environment.py` | Built | Stations are off the course. Say which one |
| C2 | Where was the wind from, and did it shift? | Station direction, and the fleet's own estimate of shifts | `windcheck.py`, `tacks.py` | Built | If stations and fleet disagree, "not enough data" |
| C3 | Which side had more wind? | No measurement on the course | none | Built, no source | Expect "not enough data" until there is a better source (T37) |
| C4 | What was the tide doing, and which side did it help? | Tide direction and strength from the archived models, and which side it favoured | `environment.py` | Built | A model, not a measurement. Say so |
| E1 | Were we late, or slow through the gate? | Boat lengths behind the PIN as we cross, and speed at crossing. Late is 3 lengths or more | `start.py` | Built | Late is not always wrong |
| E2 | Did we get rolled? | Whether we sat in a boat's wind shadow or back wind soon after the start and had to tack away, and who we did it to | `start.py` | Built | Shadow and back wind are placed on an estimated wind |
| E3 | Did we have to tack away early? | Boat lengths sailed before the first tack, and what the tack cost. Early is 20 lengths or more sooner than the leaders | `start.py` | Built | GPS shows that we tacked, not that we had to |
| E4 | Did we sail the headers? | Time on headers, by tack | `tacks.py`, `windcheck.py` | Built | Only where a shift is clear |
| E5 | Did we tack too much? | Tacks on each beat against the group | `tacks.py` | Built | Over 3 more than theirs is too many |
| E6 | Did we bang a corner? | Reached the edge of the course well before the mark, on the side that lost | `courseside.py`, `laylines.py` | Built | Limit for "corner" is still proposed |
| E7 | Were we too low, or pinching? | Angle to the wind against the group, with progress to say if it cost us | `straightline.py` | Built | Low just after a mark needs its own check |
| E8 | Did we overstand? | Count, time and extra distance past the layline | `laylines.py` | Built | A loss under 6 boat lengths is left out |
| E9 | Did we come in with extra tacks to do? | Tacks still to make from 300 m, against the group | `topcone.py` | Built |  |
| E10 | Were we wide in or slow out? | Width in, width out and speed out at each mark, against the group | `roundings.py` | Built | Wide is over 3 boat lengths in, or 2 out, and wider than theirs |
| E11 | Did we take the wrong gate? | Whether the other gate mark was worth more | `gatechoice.py` | Built | Rests on an estimated wind direction |
| E12 | Were we too high or too low? | Angle downwind against the group, with progress | `straightline.py` | Built |  |
| E13 | Did we gybe too much? | Gybes on each run against the group | `gybes.py` | Built | Over 1 more than theirs is too many |
| E14 | Did we go the wrong way? | Side of the run, where one side clearly paid | `gybes.py` | Built | Often neither side clearly paid |
| E15 | Did we have any slow tacks or gybes? | Any tack or gybe well over our own usual cost | `turncost.py` | Built | Slow is over 1.2 boat lengths more than our usual tack, or 3 more than our usual gybe |
| E16 | Which mistake hurt most? | The costliest mistake, in boat lengths, with nothing counted twice | `timesplit.py` | Built | Most of a race is still not explained |
| E17 | How do we fix it? | One line of advice for each kind of mistake, from a fixed list, and where it happened | `advice.py` | Built | The owner approved the 19 lines |
| H1 | Which mistakes keep coming back? | Measures that go the same way in most races, more often than luck would | `habits.py` | Built | Races on one day share the wind |
| H2 | Which one costs us the most? | The repeating mistake with the largest usual cost in boat lengths | `habits.py` | Built | No cost has repeated often enough yet |
| H3 | Are we getting better or worse at it? | Each repeating mistake over time, race by race | `habits.py` | Built, needs events | Needs more events |
| H4 | What do we do well every time? | Measures where we beat the group in most races | `habits.py` | Built |  |
| H5 | What should we practice next? | At most two things, taken from H1 and H2 | `habits.py` | Built | May say nothing repeats |

All of these are built. Built means it runs. No answer has been accepted by the owner yet.

## Done when

- Every question R1 to H5, V1 to V3 and P1 to P4 gives an answer or "not enough data" for Race 1, twice, with identical words.
- The owner has read the Race 1 debrief and agreed or corrected each line.

## Set aside for now

Developer dashboard, tutorial, two-boat comparison, best held speed, filters, and a best possible route. Polar and targets are restored by the owner as S7 below. Details are in the [archive](../artifacts/2026-12-30/old-plans/specification-archive.md).

## S6: VMG (owner addition, 2026-12-25)

The owner approved the section. He approved the three questions.

| ID | Question | Measured by |
|---|---|---|
| V1 | How was our VMG upwind against the leaders? | Our VMG against theirs in the same minute, on the same leg and tack, and the boat lengths that made. Each group apart. Turns left out |
| V2 | How was our VMG downwind against the leaders? | The same, downwind |
| V3 | Was the gap speed or angle? | The speed gap priced at the angle between ours and theirs. The rest is angle. Only for clear gaps |

Over the ground. No tide correction.

## S7: polars and targets (owner addition, 2026-12-25)

The locked R1–H5 measurement table above remains unchanged. The P1–P4 additions below are the engineering interpretation of the owner's instruction to restore polars and meet or exceed the old target cards; thresholds are provisional until independently validated.

| ID | Measured by | Acceptance |
|---|---|---|
| P1 | One empirical 505 polar based on steady, maneuver-free blocks from supported event graph intervals; wind bands from explicitly identified external wind-speed context, angles from supported wind estimate | Race and event views, upwind/downwind target angle, SOG in knots, projected VMG in knots, tacking/gybing angles, port and starboard separately, both top-15 comparisons separately; no unsupported reaching or wind bands |
| P2 | Within-boat/race speed-angle fit, evaluate VMG at target and ±1°, ±2°, ±3° | Angle, speed and VMG at each supported angle; explicitly distinguish observed leading-boat angle from curve optimum; do not force tangent optimum at a boundary or interpolate across unsupported holes |
| P3 | Compare own clear sailing against matched leader targets by leg/time/side and wind band; integrate supported progress deficit without double counting | Speed, angle and VMG deltas, boat lengths gained/lost where defined; qualify current effects; source-linked comparable blocks |
| P4 | Support by boat, boat-race, independent race/day, time and wind/angle range; held-out race/boat evaluation and error/sensitivity | Report sample support, missed coverage, uncertainty, current and wind provenance, fallback, source fixing; abstain on unsupported targets |

### Target-card parity gate

Use Hayling VPP's [target card](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/docs/target-card.md), [polar notes](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/plan/polar-notes.md), [v1.1 handoff](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/HANDOFF.md), and prior [research audit](https://github.com/dhagan/505-coach/blob/backup/chatgpt-before-claude-sync-2026-12-25/plan/research.md). The owner named the card drawings as the reference. Copies are in [polars/reference-cards](polars/reference-cards).

- Preserve event-wide and per-race summary tables, wind-band rows, target angle/speed/VMG/tack and gybe angles, port/starboard tables, ±1–3° sensitivity and wind evidence/caveats, and one consistent polar diagram. Align the diagram, card and underlying data. Produce print/PDF-ready output; verify numeric and visual parity with the card drawings.
- Improve on the old flat upwind curve, sparse reaching, current asymmetry, and two-race 18 kn band: fit within boat-race (not changing boat mixtures); no synthetic targets, no unverified true wind or through-water claim. Where a model-current sensitivity is performed, label it separately from ground motion. Show supported leading-boat angle when an optimum cannot be established. Never claim an optimal angle outside sampled data.
- Use 5.05 m boat length and separate race and overall top-15 leader groups. Report official membership and observed coverage separately. No held-out evaluation on training blocks. A new target or improvement claim requires actual race/boat held-out results and owner review; matching the card layout alone is not validation.
