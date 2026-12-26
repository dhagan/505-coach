# Debrief specification

1. No AI. Deterministic. The words come from templates.
2. Answers go in a summary table, as shown in the [requirements](requirements.md): **Question, Answer, How we know, How sure**.
3. **How sure** is High, Medium, Low, or Not enough data.
4. Boat park wording.
5. Hotspots on the track: the places where we gained or lost. *Maybe*
6. The leaders are the top 15 in each race and the top 15 in the final results. Keep the two apart, and say how many had tracks.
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

## Decisions

- Our boat is USA 9252.
- Overstanding under 10 seconds doesn't count. *Proposed*
- Top of the cone is the last 300 m. *Proposed*

## How each question is worked out

*Locked by the owner, 2026-12-25. Change it only when the owner says so.*

**Ready**: measured, needs its rule and words. **Partly**: some measuring missing. Nothing has been checked by hand yet.

| ID | Question | Measured by | Code | Now | Watch out for |
|---|---|---|---|---|---|
| R1 | Result: place and time behind winner, then place and gap at each mark | Finish place, time behind the winner, place and gap at each mark | `places.py` | Partly | Gaps at each mark are not on the page yet |
| R2 | Start | Seconds after the gate opened, order through it, speed as a share of our own settled speed | `start.py` | Ready |  |
| R3 | First two minutes | Metres gained on the boats that started beside us after 60 and 120 s | `start.py` | Ready |  |
| R4 | First beat | Leg 1 time and places against the group | `legs.py`, `places.py` | Ready | Boats start at different times, so place at Mark 1 leads |
| R5 | Top of the cone | Time and places over the last 300 m, and over the last tenth of the beat measured straight upwind | `topcone.py`, `places.py` | Ready | The straight-upwind figure decides good or bad |
| R6 | Mark roundings | Seconds lost in and out of each mark | `roundings.py` | Ready | One rounding is only good to about 2 s |
| R7 | Upwind | Speed, angle and progress upwind between tacks | `straightline.py` | Ready |  |
| R8 | Downwind | Speed, angle and progress downwind between gybes | `straightline.py` | Ready | Few gybes in one race |
| R9 | Maneuvers: our tacks and gybes | Number of tacks and gybes, and the usual cost of each | `turncost.py` | Ready |  |
| L1 | Did they gate early or late? | Leaders' start times beside ours and the fleet's | `start.py` | Partly | Measured for every boat, not summed up for the leaders |
| L2 | Which side did they go? | Side of the course on each leg, with their tracks drawn over ours as the how we know | `courseside.py`, `gybes.py` | Partly | Tracks are not drawn together |
| L3 | Where did they make their gains? | The tenth of each leg where the leaders gained most on us | `places.py` | Partly | Measured in steps, not summed up |
| L4 | How did they play the top of the cone? | Side they came in from, tacks left to make, time and places from 300 m | `topcone.py` | Partly | Not summed up for the leaders |
| L5 | How many tacks and gybes did they do? | Tacks and gybes on each leg | `tacks.py`, `gybes.py` | Partly | Not summed up for the leaders |
| L6 | Which gate did they take? | Left or right mark of the downwind gate, looking downwind | `gatechoice.py` | Partly | Not summed up for the leaders |
| L7 | Did they go the same way on the second beat as the first? | Side of the course on the first beat against the second | `courseside.py` | Partly | The two beats are not compared |
| C1 | How windy was it, and did it build or drop? | Station wind speed at the start and finish, and the change between | `environment.py` | Not built | Stations are off the course. Say which one |
| C2 | Where was the wind from, and did it shift? | Station direction, and the fleet's own estimate of shifts | `windcheck.py`, `tacks.py` | Partly | If stations and fleet disagree, "can't call it" |
| C3 | Which side had more wind? | No measurement on the course | none | Not built | Expect "can't call it" until there is a better source (T37) |
| C4 | What was the tide doing, and which side did it help? | Tide direction and strength from the archived models, and which side it favoured | `environment.py` | Not built | A model, not a measurement. Say so |
| E1 | Were we late, or slow through the gate? | Seconds behind the group through the gate, and speed at crossing | `start.py` | Ready | Late is not always wrong |
| E2 | Did we get rolled? | Boats that started beside us and were ahead after 120 s | `start.py` | Partly | Measured, but needs its own rule |
| E3 | Did we have to tack away early? | First tack earlier than the group, and what it cost | `start.py` | Partly | GPS shows that we tacked, not that we had to |
| E4 | Did we sail the headers? | Time on headers, by tack | `tacks.py`, `windcheck.py` | Ready | Only where a shift is clear |
| E5 | Did we tack too much? | Tacks on each beat against the group | `tacks.py` | Ready |  |
| E6 | Did we bang a corner? | Reached the edge of the course well before the mark, on the side that lost | `courseside.py`, `laylines.py` | Not built | Needs a limit for "corner" |
| E7 | Were we too low, or pinching? | Angle to the wind against the group, with progress to say if it cost us | `straightline.py` | Partly | Low just after a mark needs its own check |
| E8 | Did we overstand? | Count, time and extra distance past the layline | `laylines.py` | Ready | Short ones left out |
| E9 | Did we come in with extra tacks to do? | Tacks still to make from 300 m, against the group | `topcone.py` | Ready |  |
| E10 | Were we wide in or slow out? | Width in, width out and speed out at each mark, against the group | `roundings.py` | Partly | Widths are measured but have no rule |
| E11 | Did we take the wrong gate? | Whether the other gate mark was worth more | `gatechoice.py` | Partly | Rests on an estimated wind direction |
| E12 | Were we too high or too low? | Angle downwind against the group, with progress | `straightline.py` | Ready |  |
| E13 | Did we gybe too much? | Gybes on each run against the group | `gybes.py` | Ready |  |
| E14 | Did we go the wrong way? | Side of the run, where one side clearly paid | `gybes.py` | Ready | Often neither side clearly paid |
| E15 | Did we have any slow tacks or gybes? | Any tack or gybe well over our own usual cost | `turncost.py` | Ready | One tack is good to about 4 m, one gybe to about 10 m |
| E16 | Which mistake hurt most? | The costliest mistake, in seconds, with nothing counted twice | `timesplit.py` | Not built | Costs overlap today |
| E17 | How do we fix it? | One line of advice for each kind of mistake, from a fixed list | none | Not built | The owner approves the wording |
| H1 | Which mistakes keep coming back? | Measures that go the same way in most races, more often than luck would | `habits.py` | Ready | Races on one day share the wind |
| H2 | Which one costs us the most? | The repeating mistake with the largest usual cost in seconds | `habits.py` | Partly | No cost has repeated often enough yet |
| H3 | Are we getting better or worse at it? | Each repeating mistake over time, race by race | `habits.py` | Not built | Needs more events |
| H4 | What do we do well every time? | Measures where we beat the group in most races | `habits.py` | Partly | Computed the same way, not shown as strengths |
| H5 | What should we practice next? | At most two things, taken from H1 and H2 | `habits.py` | Ready | May say nothing repeats |

Of 42 questions, 19 are ready, 16 partly and 7 not built.

## Done when

- Every question R1 to H5 and P1 to P4 gives an answer or "not enough data" for Race 1, twice, with identical words.
- The owner has read the Race 1 debrief and agreed or corrected each line.

## Set aside for now

Developer dashboard, tutorial, two-boat comparison, best held speed, filters, and a best possible route. Polar and targets are restored by the owner as S6 below. Details are in the [archive](specification-archive.md).

## S6 — polars and targets (owner addition, 2026-12-25)

The locked R1–H5 measurement table above remains unchanged. The P1–P4 additions below are the engineering interpretation of the owner's instruction to restore polars and meet or exceed the old target PDF; thresholds are provisional until independently validated.

| ID | Measured by | Acceptance |
|---|---|---|
| P1 | One empirical 505 polar based on steady, maneuver-free blocks from supported event graph intervals; wind bands from explicitly identified external wind-speed context, angles from supported wind estimate | Race and event views, upwind/downwind target angle, SOG in knots, projected VMG in knots, tacking/gybing angles, port and starboard separately, both top-15 comparisons separately; no unsupported reaching or wind bands |
| P2 | Within-boat/race speed-angle fit, evaluate VMG at target and ±1°, ±2°, ±3° | Angle, speed and VMG at each supported angle; explicitly distinguish observed leading-boat angle from curve optimum; do not force tangent optimum at a boundary or interpolate across unsupported holes |
| P3 | Compare own clear sailing against matched leader targets by leg/time/side and wind band; integrate supported progress deficit without double counting | Speed, angle and VMG deltas, boat lengths gained/lost where defined; qualify current effects; source-linked comparable blocks |
| P4 | Support by boat, boat-race, independent race/day, time and wind/angle range; held-out race/boat evaluation and error/sensitivity | Report sample support, missed coverage, uncertainty, current and wind provenance, fallback, source fixing; abstain on unsupported targets |

### Target-card parity gate

Use Hayling VPP's [target card](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/docs/target-card.md), [polar notes](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/plan/polar-notes.md), [v1.1 handoff](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/HANDOFF.md), and prior [research audit](https://github.com/dhagan/505-coach/blob/backup/chatgpt-before-claude-sync-2026-12-25/plan/research.md). The actual target PDF was not located yet; the checked-in generated target card is the working comparison, not a claim that PDF parity has been achieved. Obtain the exact PDF and verify its pages before final acceptance.

- Preserve event-wide and per-race summary tables, wind-band rows, target angle/speed/VMG/tack and gybe angles, port/starboard tables, ±1–3° sensitivity and wind evidence/caveats, and one consistent polar diagram. Align the diagram, card and underlying data. Produce print/PDF-ready output; verify numeric and visual parity with the source PDF when available.
- Improve on the old flat upwind curve, sparse reaching, current asymmetry, and two-race 18 kn band: fit within boat-race (not changing boat mixtures); no synthetic targets, no unverified true wind or through-water claim. Where a model-current sensitivity is performed, label it separately from ground motion. Show supported leading-boat angle when an optimum cannot be established. Never claim an optimal angle outside sampled data.
- Use 5.05 m boat length and separate race and overall top-15 leader groups. Report official membership and observed coverage separately. No held-out evaluation on training blocks. A new target or improvement claim requires actual race/boat held-out results and owner review; matching the PDF layout alone is not validation.
