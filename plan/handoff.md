# Handoff

As of 2 January 2027, version 0.9. This page holds only what is true now. The [work log](work-log.md) has the story, and [artifacts/2026-12-31](../artifacts/2026-12-31/README.md) the status.

## Where things stand

- The [requirements](requirements.md) are approved by the owner and fixed. Change them only on his word, with a dated line at the bottom.
- `main` and `debrief-build/claude` are the same, merged on 2 January 2027 with the owner's yes. The `v0.9.0` tag is only in the working copy: GitHub refused the tag push (403), like `v2-short-report` before it.
- All ten Hayling races are built. The short report is 34 pages. It checks itself and prints DISAGREES if two pages clash.
- The missed tacks and gybes fix waits on branch `work/turns` for the owner's yes.
- **Next:** [tasks](tasks.md), T50.02, T50.03, T50.06, T50.07 and T50.08 are open. The owner has been asked whether to switch targets to the top ten and make each race's own leaders the main target. See [targets-top-ten](validation/targets-top-ten.md). Read [target-logic](validation/target-logic.md) first: it replaces that plan, and waits for his answer on the mock.

## How to run

`sh run.sh` does everything. [RUNBOOK.md](../RUNBOOK.md) has the options. Never run the stages by hand for results the owner will see. How we judge is in `config/coach.conf`, run settings in `config/run.conf`, and one computer's paths in `.private/run.conf`.

## Not tried for real

The TracTrac download, a run on Windows, a real second regatta, and a fuller wind file downloaded by itself.

## Worth knowing

- **Show him a mock before changing a page.** Send phone-size text, a PDF or a sharp picture.
- **Look in [validation](validation) before adding a measurement.** Pressure was added without that once.
- **Race 6 start.** Its course file has the wrong start. We use 14:23:02 UTC on 8 July, set in `config/races.json`, with the owner's approval.
- **Race 4.** USA 9252 was the pathfinder, so there is no start to judge.
- **Race 3 gate.** The GPS puts us at both gate marks, so that rounding is not judged.
- **Published results** are stored for Race 1 only. The others use the GPS finish order, and say so.
- **Don't build races in parallel.** Two passes, one race at a time.
- **Shift costs** pass their check on 3 of 20 beats. They keep their asterisk.
- **The tide model** is too coarse to tell the two sides apart on most legs.
- **The Chimet station** is on a beacon about a mile out to sea, not on the course.
- **Private output** can't be written if any folder in the path is called `docs`.
- **French Nationals 2025** are parked. The tracks are not downloaded.

## Keeping this page

Replace what is out of date; do not add layers. Put the story in the work log.
