# Agent operating instructions

How to work on 505 Coach. What the product must do is in three documents:

1. [Requirements](plan/requirements.md): what the debrief must tell the crew
2. [Specification](plan/specification.md): what the debrief must follow, decisions and how each question is worked out
3. [Tasks](plan/tasks.md): the work to build it

## Mission
Build an independent same-day 505 GPS coaching application, not a rewrite of Hayling VPP. Use original .kml.gz fleet tracks from the private legacy repository; inventory and hash inputs before processing.

## Privacy
Keep the repository private unless the owner explicitly changes visibility. Do not copy raw tracks or credentials into public artifacts.

## Code layout
Keep source adapters, normalized fixes, course/gate inference, events/wind, metrics, evidence and UI separate.

## Workflow
- Before edits, read the three documents above, plan/handoff.md, plan/architecture-draft.md, plan/prototype-acceptance.md and the competitive research.
- Work on feature branches. Merge into main only once validated.
- Run `python -m unittest discover -s tests -v`. Report actual results, not expected results.
- Keep fixtures small and readable, then validate race 1 against raw tracks.
- Update the handoff with commit, tests, blockers and next executable step.
- Never claim unattended work, deployment or Wiki sync without confirmation.
- Use the Wiki for human documentation. Versioned Markdown in the repository is the canonical source until Wiki sync is available.

## Mandatory work log
Append every substantive work session to [plan/work-log.md](plan/work-log.md), including research, failed attempts, decisions, code changes, exact test outcomes, branch/commit and next steps. Keep the log chronological and distinguish verified facts from hypotheses.

## Keeping instructions and plans current
- When work changes scope, requirements or ways of working, propose matching updates to the requirements, specification and tasks together, and to this file if needed, so they do not drift apart. Ask the owner for permission before changing any of the four. A direct owner request for the change is that permission.
- "How each question is worked out" in the specification is locked. Change it only when the owner says so.
- Nice to have: when a change adds a page, build step or check, update the GitHub workflows in `.github/workflows/` to cover it. Workflows use made-up data only; race analysis on real tracks stays on the owner's computer.
