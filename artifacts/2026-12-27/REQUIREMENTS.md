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
| N14 | The report can be made for another boat. For now, only the owner and Mike Holt (USA 9266) | Built: `-b` |
| N15 | Each race page: wind, turns made, gating early or late, VMG, and every mistake (such as overstanding) with its fix | Built |
| N16 | Regatta page: what keeps coming back, what costs most, what we do well, what to practice | Built |
| N17 | Leave out "Most of it is not explained" on each line, and the biggest losses and gains on the regatta page | Done. Said once at the end instead |
| N18 | Runs every night after racing | Built: `sh run.sh -N`. Tracks are still downloaded by hand |

## Conflicts with earlier decisions

- **Leaders:** the full debrief uses the top 15, the short report the top ten.
- **Mistakes** in the short report come from the full debrief's rules, so they are judged against the top 15, while gains and losses are against the top ten.
- **Late start:** the full debrief says late at 2 BL, the short report at 3 BL. Race 7 (2.4 BL) and Race 10 (2.6 BL) are late in one and good in the other.

## Words I could not make out

- "eddes": may be edges or eddies. Nothing was built for it.
- "apex qilueatuons": read as the key questions. No list called Apex is in either repository.
