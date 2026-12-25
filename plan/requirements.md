# Debrief requirements

Status: **first draft, 2026-12-25. Nothing here is agreed until the owner has been through it.**

What the debrief must tell a crew after a race, and why. This file says *what*. [specification.md](specification.md) says *how*, and [tasks.md](tasks.md) lists the work to build it.

## What the debrief is

From the owner on a voice call, 2026-12-25; to be confirmed as we go through this file.

- The software gives the debrief. The crew reads what the analysis found.
- It is analysis, not AI. There is no chat, and every sentence comes from a fixed rule applied to the tracks.
- It walks through the 25 questions, and more where some are missing.

## Rules for every answer

Taken from the existing specification.

1. Start with the answer in one plain sentence, then show the evidence.
2. Say who we are compared with.
3. Give the size in seconds, metres or places where the tracks support it.
4. Say when it is an estimate. If the tracks cannot answer, say "unknown" and why.
5. Say what happened, never what the crew was thinking.
6. Do not count the same loss twice.

## The 25 questions

The **must tell us** and **why it matters** columns are Claude's draft for the owner to correct. **Now** is how far Race 1 gets for USA 9252, from [coaching-questions.md](coaching-questions.md). **Agreed** stays "No" until the owner says so.

### How did the race go?

| ID | Question | The debrief must tell us | Why it matters | Now | Agreed |
|---|---|---|---|---|---|
| DB01 | Which legs cost us the most time against the top boats? | Time lost or gained on each leg against the top boats, worst leg first | Shows where to look before asking why | Partly | No |
| DB02 | Was it speed, extra distance or turns that cost us? | For each costly leg, the split between speed, extra distance and turns, and what is left unexplained | Each cause needs a different fix | Partly | No |
| DB03 | Where did we gain and lose places? | Place at each mark, and where on the leg places changed | Places are what the result is made of | Yes | No |

### Did we start well?

| ID | Question | The debrief must tell us | Why it matters | Now | Agreed |
|---|---|---|---|---|---|
| DB04 | Did we start at the right time and the right place on the gate? | When and where we crossed the gate, beside the boats that did best from it | Early or late at the gate decides which lane we get | Partly | No |
| DB05 | Were we at full speed when we crossed? | Speed as we crossed and how long it took to reach full speed | A slow crossing lets boats roll us | Yes | No |
| DB06 | One and two minutes later, were we still level with the boats that started near us? | Gap to the boats that started near us after one and two minutes | Tells a good start from a good-looking one | Yes | No |
| DB07 | Did our first tack help us or hurt us? | When we first tacked, and what we gained or lost by it | The first tack commits us to a side | Partly | No |

### Did we go the right way upwind?

| ID | Question | The debrief must tell us | Why it matters | Now | Agreed |
|---|---|---|---|---|---|
| DB08 | Which side of the beat paid, and were we on it? | Which side did better, by how much, and which side we were on | The biggest choice on most beats | Yes | No |
| DB09 | Did we sail the long tack first? | Which tack was longer at the start of the beat and whether we took it first | Keeps options open if the wind shifts | Partly | No |
| DB10 | How long did we sail on headers? | Time on headers for each tack, shown on the track | Time on a header is distance given away | Partly | No |
| DB11 | When the wind shifted, did we tack sooner or later than the top boats? | For each clear shift, how soon we tacked and how soon the top boats did | Separates seeing a shift from acting on it | Partly | No |
| DB12 | Did we tack more often than the top boats? | Our number of tacks on each beat beside theirs | Every extra tack costs, unless it bought something | Partly | No |

### How did we handle the top of the beat?

| ID | Question | The debrief must tell us | Why it matters | Now | Agreed |
|---|---|---|---|---|---|
| DB13 | How many times did we overstand, and for how long? | How many times, for how long, and the extra distance. Short ones left out | Distance past the layline is never won back | Partly | No |
| DB14 | In the last 300 to 400 metres, did we come in from the left or the right, and did it pay? | Side we came in from, and what we gained or lost from there to the mark | Boats bunch up here, so places change quickly | Partly | No |

### Were we fast enough upwind?

| ID | Question | The debrief must tell us | Why it matters | Now | Agreed |
|---|---|---|---|---|---|
| DB15 | Upwind, were we as fast as the top boats? | Straight-line speed on each beat beside the top boats | Speed problems and tactical problems need different practice | Yes | No |
| DB16 | Did we point higher or lower than them, and did it pay? | Our angle beside theirs, and whether we made more or less progress upwind | Pointing only helps if it gains ground upwind | Yes | No |
| DB17 | Are we weaker on one tack? | Port beside starboard, for speed, angle and progress | Points to rig, trim or crew position on one side | Partly | No |
| DB18 | Did we hold our speed, or fade through the leg? | Speed early in the leg beside speed late in it, compared with the top boats | Points to fitness, focus or changing conditions | Partly | No |

### How did we do downwind?

| ID | Question | The debrief must tell us | Why it matters | Now | Agreed |
|---|---|---|---|---|---|
| DB19 | Did we sail the right angle downwind: too high, or too low? | Our angle on each run beside theirs, and the progress it gave | Too high adds distance, too low loses speed | Partly | No |
| DB20 | Did we gybe at the right times and pick the side that paid? | When we gybed, which side paid, and which side we were on | The downwind version of question 8 | Partly | No |
| DB21 | Which gate mark did we choose, and was it the better one? | Which mark we took, and how boats did from each | Sets up the next beat | Partly | No |

### What did our turns and roundings cost?

| ID | Question | The debrief must tell us | Why it matters | Now | Agreed |
|---|---|---|---|---|---|
| DB22 | What did each tack cost us, and which was the worst? | Each tack's cost, worst first, with speed in, lowest speed and speed out | Shows which part of the tack to practise | Partly | No |
| DB23 | What did each gybe cost us? | Each gybe's cost, worst first, with the same three speeds | The same, for gybes | Partly | No |
| DB24 | Did we go into and come out of each mark well? | Time lost before and after each mark beside the top boats | Tells a poor approach from a poor exit | Partly | No |

### What do we work on next?

| ID | Question | The debrief must tell us | Why it matters | Now | Agreed |
|---|---|---|---|---|---|
| DB25 | What one or two things should we practise, and do they show up in every race? | At most two things, each with the races that show it. If nothing repeats, say so | Turns a race into the next training session | Partly | No |

## Questions that may be missing

Ideas from Claude, not requirements. Each needs a yes or no from the owner.

| ID | Possible question | Can GPS answer it? |
|---|---|---|
| DB26 | What was our best moment, and what should we keep doing? | Yes, from the same measures |
| DB27 | How close was this race to our own best, leg by leg? | Partly. Needs several races in similar wind |
| DB28 | Which single moment cost us the most? | Partly. Needs losses that do not overlap |
| DB29 | Did we sail in clear air, or behind other boats? | Partly. GPS shows how close boats were, not the wind they had |
| DB30 | Once we were ahead of or behind a boat, did we hold or close the gap? | Yes, for boats with tracks |
| DB31 | Did the tide help one side more than the other? | Only with tide data for the venue |

## To decide with the owner

1. **Order.** Should the debrief follow the race from start to finish, or put the biggest loss first?
2. **Length.** Should it show all the questions every time, or only the few that mattered in that race?
3. **Crew notes.** Should the crew be able to add what they saw, such as bad air or a wave, beside an answer? They would be stored as typed.
4. **R07 wording.** The specification asks the software to "generate debrief questions". If the debrief gives answers and asks nothing, R07 needs changing.
5. **Short overstand.** How many seconds is too short to mention? Still open from R11.8.
