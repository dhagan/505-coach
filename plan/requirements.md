# 505 Coach requirements

**Approved by Doug, the owner, on 30 December 2026** (Tokyo), given by voice.

This is the one list of what 505 Coach must do. It is meant to stay put. It changes only when he says so, and every change is dated at the bottom. If another document disagrees with this one, this one wins.

> **Where did we gain and lose, and why? Where did the leaders go, and why? How do we fix it?**

## Rules that never change

1. No AI in the debrief. The same tracks always give the same words.
2. Gains and losses are in boat lengths (BL). One is 5.05 m.
3. Every edge is judged on its own. An edge is the stretch between two turns. Legs are never lumped together. Habits and saved questions count edges too.
4. The one exception is **Trends**. A trend adds up the leaders' edges over the whole leg, to say which side was favored, left or right, upwind or downwind.
5. We compare with the race's top ten, and with the ten boats near us. The same everywhere: the short report, the full debrief, VMG and the targets.
6. If the GPS can't measure it, say so. A best guess gets an asterisk and is never added to a total.
7. Every answer says High, Medium or Low. If it is Low, it says why.
8. Every mistake stays in, even a Low one.
9. No two pages may disagree. The report checks itself.
10. Short, boat park words.
11. Tracks stay private and untouched.

## The short report

12. Three pages a race, then the regatta. A PDF a phone can show.
13. **Page 1:** result, start, wind, the leg by leg score (nothing is judged from it, and an asterisk shows a doubtful edge in a total), the biggest edges and why, mistakes and fixes.
14. **Page 2:** big maps. Green gained, red lost. Blue is the estimated fastest route for that leg from where we were: the best line for the wind, shifts and tide across the course, worked out from how fast the fastest boats were going at each place and time. It follows the water the top ten sailed, less so the further behind them we were. It is an estimate, and says so. Grey is the top ten. Then the other edges, and Trends: which side was favored, where the leaders went, and why.
15. **Page 3:** what we did wrong in red, what we did right in green, in a table with how sure at the end. Then each mark rounding against how the top ten rounded the same mark.
16. **Regatta pages:** which side paid on every leg, worst and best edges, mistakes over the event, habits, and how to read it.
17. It can be made for any boat.

## How we judge

18. Late is 3 BL or more behind the PIN.
19. Overstanding counts from 6 BL lost.
20. Sailing too high, too low, or on the wrong side goes on the mistakes list only if it cost 5 BL or more.
21. A wide or slow rounding is a mistake only if it cost more than the top ten's.
22. Why the leaders went there is pressure, angle or current. Each is named wherever it can be measured, and only then.
    - **Pressure:** more wind on that side.
    - **Angle:** the wind's direction favored that side. Either it shifted, or the course was skewed so one tack or gybe was much longer.
    - **Current:** more help from the tide on that side.

    "Angle" is only ever the wind. How we sailed is "higher", "lower" or "deeper", never "angle".
23. Speed is over the ground, straight from the GPS. If the tide pushed you along, that is in it.
24. What a wind shift cost is an estimate, because the GPS can't see the wind. It gets an asterisk. It is already inside the leg's loss, so it is never added on top.
25. A limit is the cut-off for calling something a mistake, like 3 BL for a late start. The owner sets some. The rest come from how the regatta's top three sailed. They sit in one short settings file.

## Words

26. Places are named by turns: "last tack before the top mark". No percentages, no clock times.
27. Upwind: higher or lower. Downwind: higher or deeper.
28. Left and right are as you look at the next mark. Gates are as you come down to them.
29. "The top ten", never "the middle of the top ten". The gap is given to the winner and to 10th.

## Running it

30. One command, `sh run.sh`, with a settings file. It must work without Claude.
31. It runs every night after racing, ready within an hour of the last race.
32. It handles other regattas, with gate starts.
33. One event graph for each race, which a person can read.
34. New questions are asked by picking simple filters.

## Also made each night

35. The tracks for a phone, one leg a page.
36. Where the winners went, for planning the next day.
37. The dashboard, the tutorial, and the target card: a printed sheet of target speeds and headings to the wind for each wind strength. It is the only page with the tide taken out.
38. The full debrief: the 49 questions below, each with an answer, how we know and how sure.

## The questions

Each is answered in a table: Question, Answer, How we know, How sure.

### S1 R: Result. How did we do?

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

### S2 L: Leaders. What did the leaders do?

**L1** Did they gate early or late?  
**L2** Which side did they go?  
**L3** Where did they make their gains?  
**L4** How did they play the top of the cone?  
**L5** How many tacks and gybes did they do?  
**L6** Which gate did they take?  
**L7** Did they go the same way on the second beat as the first?  

L6 is the downwind gate only: its left or right mark, not the start gate.

### S3 C: Conditions. What were the wind and tide doing?

**C1** How windy was it, and did it build or drop?  
**C2** Where was the wind from, and did it shift?  
**C3** Which side had more wind?  
**C4** What was the tide doing, and which side did it help?  

### S4 E: Errors. Where were our mistakes?

In race order, the same as S1.

**Start**

**E1** Were we late, or slow through the gate?  

**First two minutes**

**E2** Did we get rolled?  
**E3** Did we have to tack away early?  

**Beats**

**E4** Did we sail the headers?  
**E5** Did we tack too much?  
**E6** Did we bang a corner?  
**E7** Were we too low, or pinching?  

**Top of the cone**

**E8** Did we overstand?  
**E9** Did we come in with extra tacks to do?  

**Marks**

**E10** Were we wide in or slow out?  
**E11** Did we take the wrong gate?  

**Runs**

**E12** Were we too high or too low?  
**E13** Did we gybe too much?  
**E14** Did we go the wrong way?  

**Boat handling**

**E15** Did we have any slow tacks or gybes?  

**To finish**

**E16** Which mistake hurt most?  
**E17** How do we fix it?  

### S5 H: Habits. What do we keep getting wrong?

Across all our races.

**H1** Which mistakes keep coming back?  
**H2** Which one costs us the most?  
**H3** Are we getting better or worse at it?  
**H4** What do we do well every time?  
**H5** What should we practice next?

### S6 V: VMG. How well did we make ground to the mark?

Against the race's top ten. Over the ground, tide not removed.

**V1** How was our VMG upwind against the leaders?  
**V2** How was our VMG downwind against the leaders?  
**V3** Was the gap speed or angle?  

### S7 P: Polars and targets

**P1** What are the leading fleet's target speed, sailing angle and VMG for the wind, upwind and downwind?
**P2** What speed and VMG change should we expect if we sail 1, 2 or 3 degrees higher or lower?
**P3** How did our steady port and starboard sailing compare with the relevant targets?
**P4** How reliable are these targets, and which wind bands, angles and tacks are unsupported?

One empirical polar and a printable target card, at least matching the prior Hayling target cards in coverage, usefulness and traceability. Do not treat historical estimates as measured targets.

## Maybe later

- **Clean air:** how much of each beat we sailed in other boats' bad air. Interesting, but hard to show, because boats further back always get more of it.

## Left out

Crew questions. "One or two things to work on". The last 20 BL into marks.

## Changes

| Date | Change |
|---|---|
| 30 December 2026 | Approved. Made from the 25 December requirements, the short report's N1 to N42 and the owner's comments |
| 31 December 2026 | Rule 14: the blue line follows what the leaders did, less so the further behind we were. Doug asked for it |

How each question is worked out: [specification](specification.md). The work to build it: [tasks](tasks.md).
