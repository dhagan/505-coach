# 505 Coach

A race debrief for a 505 crew, made from the whole fleet's GPS tracks. It says where you gained and lost, in boat lengths, and why. No AI runs in it. Everything stays on your computer.

**Where are we?** [Status, on one page](artifacts/2026-12-30/README.md)

## First steps

1. Set up once: [first time on a computer](RUNBOOK.md#first-time-on-a-computer).
2. Run it:
   ```sh
   sh run.sh
   ```
3. Open the short report, `.private/reports/summary.pdf`. The [runbook](RUNBOOK.md) lists the other pages, the nightly run and what to do if a step fails.
4. See how it works: [tutorial, from tracks to a debrief](docs/debrief-tutorial.md).

Reports already made for Hayling are in [artifacts/2026-12-27](artifacts/2026-12-27/README.md).

## Working on it

- [Rules for agents](AGENTS.md)
- [Requirements](plan/requirements.md), [specification](plan/specification.md) and [tasks](plan/tasks.md)
- [Handoff](plan/handoff.md), [where each requirement stands](artifacts/2026-12-30/old-plans/traceability.md) and the [work log](plan/work-log.md)

Never commit tracks, results that aren't published, passwords or anything in `.private`.
