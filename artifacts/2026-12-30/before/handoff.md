# Handoff

As of 28 December 2026, on `debrief-build/claude`. This page holds only what is true now. Earlier layers are in the project history, and the [work log](../../../plan/work-log.md) has the full story.

## What exists

505 Coach turns fleet GPS tracks from a gate-start regatta into a debrief for USA 9252, the same day, with no AI. All ten Hayling races are built.

| What | State |
|---|---|
| Full debrief, 49 questions a race | Built. 450 of 490 answers given, the other 40 say "not enough data" |
| Short report, for any boat | Built: three pages a race. The owner is reviewing Race 1 |
| Tracks for a phone, where the winners went, questions page | Built |
| Dashboard and tutorial, on one shared map of the run | Built |
| Nightly run, `sh run.sh -N` | Built. Downloads have met only made-up data. A new day's wind file is dropped in the weather folder, checked and used |
| Another regatta | Built: `config/new-regatta.conf`. Tried only on a made-up one. Gate starts only |

`main` on GitHub has all of this. The owner said yes to the merge on 28 December, and both branches were at `a54a91d`.

## How to run

`sh run.sh` does everything. [RUNBOOK.md](../../../RUNBOOK.md) has the options, the nightly routine and what to do when a step fails. Never run the stages by hand for results the owner will see.

How we judge is in `config/coach.conf`. The paths on one computer are in `.private/run.conf`.

## What is verified

- 591 tests pass.
- An independent recompute from raw tracks backs the report's core numbers for Races 1, 2, 4, 6 and 9.
- A practice night with two new races took 8 min 33 s, without the download.
- All ten races pass the check from each debrief answer back to its GPS points.
- Race 1 built again from raw tracks, in a clean copy: the debrief is identical byte for byte.
- A race takes 1 to 4 minutes to build, depending on what else the computer is doing.

## What is not

- The owner has accepted no answer. Only the leg boundaries (T10a) are accepted.
- The short report's own sums have tests, but no check back to the GPS points like the debrief's.
- The TracTrac download, a run on Windows, and a real second regatta.
- Published race results are stored for Race 1 only. Races 2 to 10 use the GPS finish order, and say so.

Every requirement, one by one: [traceability](../old-plans/traceability.md). Every task: [tasks](tasks.md).

## Waiting on the owner

1. Read the Race 1 debrief line by line (T42.02). Everything else waits behind this.
2. Say whether the three-page race is the right shape, so N1 to N42 can go into the requirements.
   Small choices are listed in `artifacts/2026-12-28/README.md`.
3. One leader group or two: the short report uses the top ten, the full debrief the top 15.
4. Try `sh run.sh fetch` on his own computer.

**Next step:** go on with Race 1 with the owner, from Run 1 and Beat 2.

## Worth knowing

- **Race 6 start.** Its course file has the wrong start. We use the moment the gate boat opened the gate, 14:23:02 UTC on 8 July, set in `config/races.json`. The owner approved it, and the build says so.
- **Race 4.** USA 9252 was the pathfinder: the published list says so, and its track stays beside the gate boat. So there is no start to judge. He does not remember it.
- **Light-wind gybes.** In Races 7 to 10 the fleet's two downwind courses are close together, so the limits for a gybe shrink with them. Some gybes are still missed. [Evidence](../../../plan/validation/light-wind-gybes.md).
- **Race 10, Run 2** shows two gybes in a row onto port. One was missed, or the second is the rounding.
- **Which side had more wind** can't be worked out from the fleet's speed. Tested, and port and starboard disagree. [Evidence](../../../plan/validation/wind-by-side.md). It needs wind measured on the course.
- **Tide.** Never corrected for in the debrief or the short report. Only the separate target card takes it out.
- **Boats ahead pull away** on second beats, so a loss to the top ten is not all ours. That is why "near you" sits beside it.
- **Don't build races in parallel.** Race 9 once came out of step with the habits file. Two passes, one race at a time.
- **Shift costs** pass their check on only 3 of 20 beats. They keep their asterisk and are never added to measured totals.
- **Limits** come from [how the regatta's top three sailed](../../../plan/validation/top-three-limits.md), or from the owner.
- **Target cards.** The owner's SVG cards are the reference. There is no PDF original. [Polar notes](../../../plan/polars/README.md).
- **Private output** can't be written if any folder in the path is called `docs`. That guard also stops a copy of the project kept in a folder with that name.

**Other regattas.** The owner wants to load more. Keep new work free of anything only true at Hayling. Each event needs its own tracks, course files, results, wind stations and tide, the top three that set the limits, and the start rule. Today the limits, the results and the first choice of station (Chimet) are Hayling's. No database until questions run across events; try SQLite first.

**He said no to:** the last 20 lengths into marks in the report, "one or two things to work on", habit gating, and crew questions. Clean air is a possible to-do (30 December).

## Keeping this page

Replace what is out of date; do not add layers. Put the story in the work log.
