# 505 Coach requirements, the draft with his comments

**Approved on 30 December 2026** and moved to [plan/requirements.md](../../plan/requirements.md). Kept for the record.

**Draft for the owner, 30 December 2026.** One list, made from `plan/requirements.md`, the short report's N1 to N42 and this week's decisions. Where two disagreed, the newest word won. Nothing is replaced until he says yes.

> **Where did we gain and lose, and why? Where did the leaders go, and why? How do we fix it?**

## Rules that never change

1. No AI in the debrief. The same tracks always give the same words.
2. Gains and losses are in boat lengths (BL). One is 5.05 m.
3. Every edge is judged on its own. An edge is the stretch between two turns. Legs are never lumped together. Habits and saved questions count edges too. *(His comment, 30 December)*
4. The one exception is **Trends**. A trend adds up the leaders' edges over the whole leg, to say which side was favored, left or right, upwind or downwind. *(His comment, 30 December)*
5. We compare with the race's top ten, and with the ten boats near us. The same everywhere: the short report, the full debrief, VMG and the targets. *(His comment, 30 December)*
6. If the GPS can't measure it, say so. A best guess gets an asterisk and is never added to a total.
7. Every answer says High, Medium or Low. If it is Low, it says why.
8. Every mistake stays in, even a Low one.
9. No two pages may disagree. The report checks itself.
10. Short, boat park words.
11. Tracks stay private and untouched.

## The short report

12. Three pages a race, then the regatta. A PDF a phone can show.
13. **Page 1:** result, start, wind, gains and losses by leg, the biggest edges and why, mistakes and fixes.
14. **Page 2:** big maps. Green gained, red lost. Blue is the best leg sailed by any boat in the fleet. *(His comment, 30 December. Was: the best boat near us)* Grey is the top ten. Then the other edges, and Trends: which side was favored, where the leaders went, and why.
15. **Page 3:** what we did wrong in red, what we did right in green, in a table with how sure at the end. Then each mark rounding against how the top ten rounded the same mark.
16. **Regatta pages:** which side paid on every leg, worst and best edges, mistakes over the event, habits, and how to read it.
17. It can be made for any boat.

## How we judge

18. Late is 3 BL or more behind the PIN.
19. Overstanding counts from 6 BL lost.
20. Sailing too high, too low, or on the wrong side goes on the mistakes list only if it cost 5 BL or more. *(His comment, 30 December: reworded, and 5 is fine)*
21. A wide or slow rounding is a mistake only if it cost more than the top ten's.
22. Why the leaders went there is pressure, angle or current. Each is named wherever it can be measured, and only then.
    - **Pressure:** more wind on that side.
    - **Angle:** the wind's direction favored that side. Either it shifted, or the course was skewed so one tack or gybe was much longer.
    - **Current:** more help from the tide on that side.

    "Angle" is only ever the wind. How we sailed is "higher", "lower" or "deeper", never "angle". *(His comment, 30 December)*
23. Speed is over the ground, straight from the GPS. If the tide pushed you along, that is in it. *(His wording, 30 December)*
24. What a wind shift cost is an estimate, because the GPS can't see the wind. It gets an asterisk. It is already inside the leg's loss, so it is never added on top. *(His comment, 30 December: reworded)*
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

Unchanged from the list approved on 25 December. *(He read them again on 30 December and likes them as they are)*

- **Result (R1 to R9):** result, start, first two minutes, first beat, top of the cone, roundings, upwind, downwind, tacks and gybes.
- **Leaders (L1 to L7):** gate early or late, which side, where they gained, top of the cone, tacks and gybes, which gate, same way on the second beat.
- **Conditions (C1 to C4):** how windy, where from and did it shift, which side had more, tide.
- **Errors (E1 to E17):** late or slow start, rolled, tacked away early, headers, too many tacks, corner, too low or pinching, overstood, extra tacks at the top, wide or slow rounding, wrong gate, too high or too low downwind, too many gybes, wrong way, slow turns, which hurt most, how to fix it.
- **Habits (H1 to H5):** what keeps coming back, what costs most, better or worse, what we do well, what to practice.
- **VMG (V1 to V3):** upwind, downwind, speed or angle.
- **Targets (P1 to P4):** target speed and angle, what a few degrees cost, how we compared, how far to trust them.

## Maybe later

- **Clean air:** how much of each beat we sailed in other boats' bad air. Interesting, but hard to show, because boats further back always get more of it. *(His comment, 30 December: a possible to-do)*

## Left out

Crew questions. "One or two things to work on". The last 20 BL into marks.

## What changed in the merge

| Was | Now |
|---|---|
| Leaders are the top 15 | The race's top ten |
| Places by leg, percentage and metres | Named by turns |
| Low mistakes left out of page 3 | All in, with why |
| Port and starboard added up over a leg | Every edge on its own |
| "Not known" for why | Pressure, angle, current, or can't tell |

## Still to decide

- **A.** Doubtful edges are still inside the leg totals, which breaks rule 6. Take them out?
