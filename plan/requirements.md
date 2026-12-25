# Debrief requirements

> **What worked? What didn't work? And how do we fix it?**

## Sections

**S1** How did we do? (R for Result)  
**S2** What did the leaders do? (L for Leaders)  
**S3** What were the wind and tide doing? (C for Conditions)  
**S4** Where were our mistakes? (M for Mistakes)  
**S5** What do we keep getting wrong? (H for Habits)  

Short, in boat park language. The code measures the tracks and fixed rules pick the words, so the same race always gives the same debrief. Where no rule fits it says "can't call it".

## How it works

Debrief analysis is derived by track analysis, not AI.

| Question | Answer | How we know | How sure |
|---|---|---|---|
| Did we gybe too much? | Yes, 3 to their 1 | Counted from the tracks | 95% |

*Example only. The 95% shows the layout, it is not a real score.*

### S1: How did we do? (R for Result)

How it went, leg by leg. One short line each.

**R1** Result: place and time behind winner, then place and gap at each mark  
**R2** Start  
**R3** First two minutes  
**R4** First beat  
**R5** Top of the cone  
**R6** Mark roundings  
**R7** Upwind  
**R8** Downwind  
**R9** Maneuvers: our tacks and gybes  

### S2: What did the leaders do? (L for Leaders)

**L1** Did they gate early or late?  
**L2** Which side did they go?  
**L3** Where did they make their gains?  
**L4** How did they play the top of the cone?  
**L5** How many tacks and gybes did they do?  
**L6** Where did they sail compared with us?  
**L7** Which gate did they take?  
**L8** Did they go the same way on the second beat as the first?  

L7 is the downwind gate only: its left or right mark, not the start gate.

### S3: What were the wind and tide doing? (C for Conditions)

**C1** How windy was it, and did it build or drop?  
**C2** Where was the wind from, and did it shift?  
**C3** Which side had more wind?  
**C4** What was the tide doing, and which side did it help?  

### S4: Where were our mistakes? (M for Mistakes)

In race order, the same as S1.

**Start**

**M1** Were we late, or slow through the gate?  

**First two minutes**

**M2** Did we get rolled?  
**M3** Did we have to tack away early?  

**Beats**

**M4** Did we sail the headers?  
**M5** Did we tack too much?  
**M6** Did we bang a corner?  
**M7** Were we too low, or pinching?  

**Top of the cone**

**M8** Did we overstand?  
**M9** Did we come in with extra tacks to do?  

**Marks**

**M10** Were we wide in or slow out?  
**M11** Did we take the wrong gate?  

**Runs**

**M12** Were we too high or too low?  
**M13** Did we gybe too much?  
**M14** Did we go the wrong way?  

**Boat handling**

**M15** Did we have any slow tacks or gybes?  

**To finish**

**M16** Which mistake hurt most?  
**M17** How do we fix it?  

### S5: What do we keep getting wrong? (H for Habits)

Across all our races.

**H1** Which mistakes keep coming back?  
**H2** Which one costs us the most?  
**H3** Are we getting better or worse at it?  
**H4** What do we do well every time?  
**H5** What should we practice next?  

---

# Earlier draft, to be folded in when the interview ends

## Still open from the interview

Still open for S1:

- **Where good, OK and bad begin** for each line. Proposed for the start, not confirmed: good if we beat more than half the boats around us after two minutes, OK if about even, bad if we lost to most of them.
- Two lines suggested by Claude, not confirmed: did we have clear air, and which one mistake hurt most.
- "Sailing low just after a mark" was a one-off check. The software does not measure it yet.

Still open for S2:

- **Who the leaders are:** the winner, the top 3 or the top 15.

S5 is a proposal, not agreed yet.

"How sure" is a percentage from testing the code, such as how often it was right on turns checked by hand. Until there is a real score the box stays empty, never a made-up number.

Status: **first draft, 2026-12-25. Nothing here is agreed until the owner has been through it.**

What the debrief must tell a crew after a race, and why. This file says *what*. [specification.md](specification.md) says *how*, and [tasks.md](tasks.md) lists the work to build it.

## What the debrief is

From the owner on a voice call, 2026-12-25; to be confirmed as we go through this file.

- The software gives the debrief. The crew reads what the analysis found.
- It is analysis, not AI. There is no chat, and every sentence comes from a fixed rule applied to the tracks.
- It walks through the 25 questions, and more where some are missing.

## What the crew sees first

The list of mistakes, at the top of the debrief: how many, then each one, costliest first. The 25 questions sit underneath as the way each mistake was found.

Each mistake must say (Claude's draft, for the owner to correct):

| Part | Example of what it holds |
|---|---|
| What | One plain sentence |
| Where | Leg and time, opening that spot on the track |
| Cost | Seconds or metres, and places if any went there |
| How to correct it | One thing to do differently, from a fixed list of advice and never made up for the race |
| How sure | Clear, likely or cannot tell |

**What counts as a mistake** (Claude's draft). All three must hold:

1. It cost time, distance or places by more than the tracks' own error.
2. It was something the crew could have done differently.
3. The boats we are compared with mostly did not do it, or did it at less cost.

A loss that fails the second or third test, or whose cause the tracks cannot show, goes under "Lost time we cannot explain" and is not called a mistake. The count never includes the same loss twice.

## The first eight sections (being replaced)

Each mistake belongs to one section. The first list of seven was proposed on the call; the owner added the best track on the course, gating early or late, and the top of the cone. The race result (DB01 to DB03) sits above the parts, with the list of mistakes.

| # | Part | What it settles | Questions |
|---:|---|---|---|
| 1 | Gate start | Gate early or late, and did we get away cleanly? | DB04, DB05, DB06, DB07, DB32 |
| 2 | **Best track on the course, against ours** | Where should we have gone, where did the winners go, and were we on lifts or headers? | DB08, DB09, DB10, DB11, DB33, DB34, DB35 |
| 3 | Top of the cone | The last 300 to 400 m to the windward mark | DB13, DB14 |
| 4 | Upwind boat handling | How often we tack and what each one costs | DB12, DB22 |
| 5 | Mark roundings | Into and out of each mark, and which gate mark | DB21, DB24 |
| 6 | Downwind | Angles, gybes and side | DB19, DB20, DB23 |
| 7 | Speed and pointing | Us against the top boats in a straight line | DB15, DB16, DB17, DB18 |
| 8 | Habits | What repeats across races, and what to practise | DB25 |

### Best track on the course, against ours

"Best track" can mean three things. The debrief must always say which one it is showing.

| | Best track | What it takes | Now |
|---|---|---|---|
| A | **Where the winners went.** The tracks of the boats that did best on that leg, drawn with ours | Tracks only | Each boat can be opened in the replay. The leg's best tracks are not drawn together or summed up |
| B | **Best of what was sailed.** For each part of the leg, the boats that gained most, and what they did that we did not | Tracks only. Boats in the same place at different times had different wind | Not built |
| C | **Best possible route.** With hindsight, the route that would have been fastest in that wind | A map of the wind over the whole course and time. GPS only gives an estimate, and Race 1's first beat had no clear shift | Not built. The specification rules out an unsupported wind map, so this needs the owner's decision |

Claude suggests A first, then B, with C only where the wind estimate holds up.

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

## Questions the owner added

From the voice call, 2026-12-25. The owner also named the top of the cone, which DB14 covers.

| ID | Question | The debrief must tell us | Can GPS answer it? | Now |
|---|---|---|---|---|
| DB32 | Should we have gated early or late? | How early, middle and late starters did by Mark 1, in this race and over the event, beside when we went | Partly. Good boats may simply choose to go early or late, so one race cannot settle it | Only our own time and place on the gate |
| DB33 | Where did the winners go? | The tracks of the best boats on each leg drawn with ours, and in one sentence where they parted from us | Yes | Side of the course only |
| DB34 | When were we on lifts and when on headers? | The track coloured by lift and header with times, beside the winners' at the same moment | Partly. Only where the fleet shows a clear shift | Headers on leg 4 only, and doubtful |
| DB35 | What was the best track, and what did ours cost against it? | The distance and time between our route and the best one, and the few choices that made the difference | Partly. See A, B and C above | Extra distance only |

## Worked example: Race 1, USA 9252

To test the tenet on a real race. From the existing evidence, not checked by hand, compared with the other race top 15 boats. All times are UTC.

| | What | Where | Cost | How to correct it (draft) | How sure |
|---|---|---|---|---|---|
| 1 | Sailed further than they did up the second beat, with 7 tacks against a typical 3.5 | Leg 4. The 3 places lost on this leg went before the first tack, so the tacks did not cause them | About 60 s | Fewer tacks: tack only for a header, a layline or clear air | Extra distance clear, reason not |
| 2 | Sailed further on the second run, higher on port | Leg 5 | About 28 s, less 11 s won back by speed; 2 places | Sail lower on port and check progress against a training partner | Extra distance clear, reason likely |
| 3 | Gybed 3 times where they mostly gybed once, and sailed further | Leg 3 | About 24 s; 3 places | Pick a side before the mark and gybe once | Cost clear, reason likely |
| 4 | One slow gybe, about twice our usual cost | Leg 5, 13:09:01 | About 5 s more than usual | Practise gybes at race speed | Likely |

- **Low out of the gate** on leg 4 fits the three lost places better: about 5 degrees lower at the same speed, about 30 m. It is a one-off check, not yet in the software.
- **Lost time we cannot explain:** about 42 s on leg 1. The top boats differed too much from each other to name a cause.
- **Not mistakes:** upwind speed, the cost of each tack, the start, and overstanding were all level with the top boats or better, or not clearly worse.
- Mistake 4 falls inside leg 5, so its seconds must not be added to mistake 2 without checking for overlap.
- The advice column does not exist in the software yet.

## To decide with the owner

1. **What counts as a mistake.** Do the three tests above match how you would judge it?
2. **Length.** Should it show every mistake, or only the few that cost the most?
3. **Crew notes.** Should the crew be able to add what they saw, such as bad air or a wave, beside an answer? They would be stored as typed.
4. **R07 wording.** The specification asks the software to "generate debrief questions". If the debrief gives answers and asks nothing, R07 needs changing.
5. **Short overstand.** How many seconds is too short to mention? Still open from R11.8.
