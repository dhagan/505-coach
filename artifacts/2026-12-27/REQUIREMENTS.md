# Requirements for the short report

From the owner's messages of 27 December 2026 (Tokyo). These are not yet in [plan/requirements.md](../../plan/requirements.md); they go there once he has approved the prototype.

**In one line:** where were my gains and losses and why, and where did the leaders go and why?

| # | Requirement | Prototype |
|---|---|---|
| N1 | Looks like the ten-race PDF: short, mostly tables | Built |
| N2 | One summary page and one hotspot map per race | Built |
| N3 | Gains and losses leg by leg, in boat lengths against the leaders | Built |
| N4 | Where we were higher, lower, faster or slower | Built, by leg and tack |
| N5 | When we gained and lost, by leg and percentage | Built |
| N6 | Turns and mark roundings counted | Built |
| N7 | Leaders are the race's top ten, marking those also top ten overall | Built |
| N8 | The start is measured against the ten boats nearest us | Built |
| N9 | 2.6 BL behind the PIN is a good start | Built as: under 3 BL is good |
| N10 | Where the leaders went and why, in its own section | Built. The reason is often "Not known" |
| N11 | Which side was favored, every race, by leg | Built, and in [SIDES.md](SIDES.md) |
| N12 | Runs without AI, from one sh script with settings, every time | Built: `run.sh`, [runbook](../../RUNBOOK.md) |
| N13 | The regatta summary comes last | Built |
| N14 | The report can be made for another boat. Made for all nine American boats | Built: `-b` |
| N15 | Each race page: wind, turns made, gating early or late, VMG, and every mistake (such as overstanding) with its fix | Built |
| N16 | Regatta page: what keeps coming back, what costs most, what we do well, what to practice | Built |
| N17 | Leave out "Most of it is not explained" on each line, and the biggest losses and gains on the regatta page | Done. Said once at the end instead |
| N18 | Runs every night after racing | Built: `sh run.sh -N`. Tracks are still downloaded by hand |

## Second round, 27 December, afternoon

Settled with the owner. None of these are built yet.

| # | Requirement | State |
|---|---|---|
| N19 | A start is late at 3 BL or more behind the PIN, in both reports | Settled |
| N20 | Mistakes are judged against the race's top ten, like gains and losses | Settled |
| N21 | Gains and losses for each edge: the straight sailing on port or starboard, between turns and roundings | Settled. "Eddes" was edges, port or starboard. Read as tacks, not sides of the course |
| N22 | The nightly run handles each day's new races by itself, including getting the tracks | Settled. `hayling-vpp` has TracTrac download scripts to start from; not tried yet |
| N23 | Places are named by turns, such as "last tack before the top mark" or "last gybe to the gate". No percentages, which cover big stretches | Settled |
| N24 | Different words upwind and downwind | Settled. The word list is proposed |
| N25 | Turns are numbered with arrows on the plot: T1 S→P, G1 P→S. Tables use words | Settled |
| N26 | No "middle of the top ten". The finish is given behind the winner and behind 10th. Legs say "the top ten" | Settled |
| N27 | Assumptions and conventions are easy to find, readable and few. What can be a setting is one | Proposed: one short `config/coach.conf`, and a box of conventions and settings used at the end of the report |
| N28 | Downwind, say "deeper", not "lower" | Settled |
| N29 | Gates are named as you look at them coming down the run. The right gate is the right-hand turn | Settled. The gate choice is already worked out looking downwind; make the wording say so everywhere |

**Still open**

- Sides of the course on runs: looking upwind, as now, or downwind like the gates?
- Which settings belong in the short file.

**Found on the way:** Race 10, Run 2 has two gybes in a row onto port, the second at the gate. One was missed, or the second is the rounding. A check that turns alternate would catch this.
