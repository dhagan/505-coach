# Requirements for the short report

**Replaced on 30 December 2026** by [plan/requirements.md](../../plan/requirements.md). Kept for the record.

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

Settled with the owner. Built only where it says so.

| # | Requirement | State |
|---|---|---|
| N19 | A start is late at 3 BL or more behind the PIN, in both reports | Built |
| N20 | Mistakes are judged against the race's top ten, like gains and losses | Built in the short report. The full debrief still uses the top 15 |
| N21 | Gains and losses for each edge: the straight sailing on port or starboard, between turns and roundings | Built: each race's map page, and piece by piece in the tracks |
| N22 | The nightly run handles each day's new races by itself, including getting the tracks | Built: `sh run.sh -N`. Tested only with made-up downloads. Wind files are still by hand |
| N23 | Places are named by turns, such as "last tack before the top mark" or "last gybe to the gate". No percentages, which cover big stretches | Built |
| N24 | Different words upwind and downwind | Built |
| N25 | Turns are numbered with arrows on the plot: T1 S→P, G1 P→S. Tables use words | Built. An arrow is left out where there is no room for it |
| N26 | No "middle of the top ten". The finish is given behind the winner and behind 10th. Legs say "the top ten" | Built |
| N27 | Assumptions and conventions are easy to find, readable and few. What can be a setting is one | Built: [`config/coach.conf`](../../config/coach.conf) and "How to read this" on the last page |
| N28 | Downwind, say "deeper", not "lower" | Built, in the full debrief too |
| N29 | Gates are named as you look at them coming down the run. The right gate is the right-hand turn | Built |
| N30 | Consider what each wind shift cost, in BL. Be super careful: every such figure carries an asterisk and is never added to the measured totals | Built, with a stricter check: the wind from half the fleet has to explain who gained in the other half. 3 of 20 beats pass |
| N31 | The dashboard is a run map: the high-level steps, the Python behind each, and how the last run went. The tutorial is how it works. Both use the same map | Built: `coach/runmap.py` feeds both |
| N32 | One event graph, the same for every boat, holding each race as a chain of pieces: straight parts on port or starboard, turns and roundings. An index, always made from the graph, lines boats up by stretch of water, by minute and tack, or by kind of turn | Built: `pieces.json` in each race folder |
| N33 | Where the winners went, on every leg and over the regatta, for planning the next day. Kept apart from which side paid | Built: `summary-winners.pdf` |
| N34 | Higher or lower and faster or slower upwind, deeper or higher and faster or slower downwind. No labels on the plot; a short code in the table at most, such as HF | Settled |
| N35 | New questions are asked by picking simple filters. No AI | Built: `summary-questions.html` and `config/questions.conf` |
| N36 | Where the GPS can't settle something, show the best guess with an asterisk | Built |
| N37 | The winners are the race's top ten. The planning page shows, for each leg: the first side they took and whether it paid, their gate and laylines, all matched to wind and tide, and one map of their tracks | Built, as four small maps a race and not one big one |
| N38 | On runs, left and right are named looking downwind, like the gates. On beats, looking upwind | Already so in the measurements. The wording said "up the leg", which misled; fixed |
| N40 | Rich tracks for a phone: readable, not crowded, detail on a tap | Built: `coach/trackview.py`, one page for all races |
| N41 | The tracks as a PDF a phone can show: one leg a page, the plot on top and the pieces underneath | Built |
| N42 | Boats that are ahead pull away, so a loss to the top ten is not all ours. Compare with the boats around us as well | Built: "Near you" beside "Top ten" |

**The rich get richer, tested on all ten races.** On every one of the ten second beats, boats further up at the mark before gained more, even after allowing for how good they are: about 5 BL for each 10 places. On runs there was no clear pattern (11 of 19). Being ahead may also just mean having a good day, so this is a link and not proof of cleaner air.

Against the ten boats nearest us at the mark before, our runs come out at +21 BL in total, not -408, and our second beats at -82, not -283. We beat those neighbours on 11 of 19 runs. So slower progress downwind is true against the regatta's leaders, and not against the boats around us.
| N39 | The nightly report is ready within an hour of the last race | Settled. Building takes 2 to 4 minutes; getting the tracks is the unknown |

**Found on the way:** Race 10, Run 2 has two gybes in a row onto port, the second at the gate. One was missed, or the second is the rounding. A check that turns alternate would catch this.
