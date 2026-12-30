# Debrief requirements

> **What worked? What didn't work? And how do we fix it?**

## Sections

**S1 R: Result.** How did we do?  
**S2 L: Leaders.** What did the leaders do?  
**S3 C: Conditions.** What were the wind and tide doing?  
**S4 E: Errors.** Where were our mistakes?  
**S5 H: Habits.** What do we keep getting wrong?  
**S6 V: VMG.** How well did we make ground to the mark?  
**S7 P: Polars and targets.** How fast should we sail, at what angle, in these conditions?

Short, in boat park language. The code measures the tracks and fixed rules pick the words, so the same race always gives the same debrief. Where no rule fits it says "not enough data".

## How it works

Debrief analysis is derived by track analysis, not AI.

| Question | Answer | How we know | How sure |
|---|---|---|---|
| Did we gybe too much? | Yes, 3 to their 1 | Counted from the tracks | High |

*Example only. How sure is High, Medium, Low, or Not enough data.*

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

Against the race top 15 and the overall top 15, kept apart. Over the ground, tide not removed.

**V1** How was our VMG upwind against the leaders?  
**V2** How was our VMG downwind against the leaders?  
**V3** Was the gap speed or angle?  

### S7 P: Polars and targets

**P1** What are the leading fleet's target speed, sailing angle and VMG for the wind, upwind and downwind?
**P2** What speed and VMG change should we expect if we sail 1, 2 or 3 degrees higher or lower?
**P3** How did our steady port and starboard sailing compare with the relevant targets?
**P4** How reliable are these targets, and which wind bands, angles and tacks are unsupported?

One empirical polar and a printable target card, at least matching the prior Hayling target cards in coverage, usefulness and traceability. Do not treat historical estimates as measured targets. Retain the distinct overall and race leader cohorts.

How each question is worked out: [specification](specification.md). The work to build it: [tasks](tasks.md).
