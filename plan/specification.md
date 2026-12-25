# Debrief specification

How the debrief in [requirements.md](requirements.md) is worked out. The work to build it is in [tasks.md](tasks.md). Only what applies now is here; the earlier, longer version is in [specification-archive.md](specification-archive.md).

SHALL means it must. *Proposed* means Claude's suggestion, waiting for the owner.

## Rules for the debrief (R12)

- R12.1: No AI. Each answer SHALL come from measured values, a rule and a sentence template kept in one versioned file. The same race SHALL always give the same words.
- R12.2: Every question SHALL show one line: question, answer, how we know, how sure. The answer opens the place on the track where there is one.
- R12.3: Where support is missing the answer SHALL be "can't call it" with the reason. It SHALL NOT guess or say what the crew was thinking.
- R12.4: "How sure" SHALL be a percentage from checking the code against answers checked by hand, with the number checked beside it. Until then the box stays empty.
- R12.5: Good, OK and bad: better than the middle boat of the group by more than the measuring error is good, worse by more than it is bad, anything between is OK. *Proposed.*
- R12.6: The group is the race top 15 without us. "The leaders" in S2 are the first three finishers, without us. *Proposed.*
- R12.7: It is a mistake only if it cost more than the measuring error, we could have done it differently, and most of the group did it better. Other losses are listed as "can't explain". *Proposed.*
- R12.8: One loss SHALL NOT be counted under two mistakes.
- R12.9: Short boat park wording. Advice (E17) comes only from a list the owner has approved.

## Rules kept from before

These keep their old numbers.

| ID | Rule |
|---|---|
| R01 | Picking an answer opens the same moment on the map, the speed plot and the evidence |
| R02 | Name the group and how many boats are in it. Leave us out of our own comparison. Say when a boat has no track, and never swap in another |
| R04 | Name the wind source: measured, modeled or estimated from the fleet. Where sources disagree, "can't call it". New sources (T37) are tested against the stations first |
| R06 | The start is a moving gate, not a fixed line. A crossing that cannot be placed stays unknown |
| R08 | A race's files in, a debrief out, the same day |
| R09 | The tracks are enough. Speed and angle are over the ground, never called boat speed through the water or measured wind |

Tracks and evidence:
- Keep the original files, their hashes and their point numbers. Times are in UTC.
- Never measure across a gap in the GPS. Unknown time is shown as unknown.
- Every number links to its track points, method version and units.
- Port and starboard come from which of the fleet's two courses a boat is on.
- Short overstands are left out of the count. The limit is 10 seconds until the owner sets one.
- Top of the cone is the last 300 to 400 m to each windward mark, using 300 m until the owner picks.
- Tracks stay private and out of `docs/`.

## How each question is worked out

R1 to R9 here are debrief questions, not the rules R01 to R12, which always have two digits.

**Ready** means the measurement exists for our boat, so only the rule and the words are missing. **Partly** means some measuring or summing up is missing. No question has its final rule yet, and nobody has checked the measurements by hand.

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

- Every question R1 to H5 gives an answer or "can't call it" for Race 1, twice, with identical words.
- The owner has read the Race 1 debrief and agreed or corrected each line.

## Set aside for now

Not part of the debrief. The details are in the archive: the developer dashboard and tutorial (R10), the wind-relative gap measures and boat lengths (R03), comparing two chosen boats (R11.11), best held speed (R11.12), shared filters (R11.13), a polar, and a best possible route with hindsight, which needs a wind map that no source supports yet.
