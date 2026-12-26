# 505 Coach, 25 December 2026

Everything needed to get back to exactly where this project stood tonight. Start here.

## In one minute

505 Coach reads the fleet's GPS tracks after a race and answers 49 questions for the crew: what worked, what didn't, and how do we fix it. No AI runs in it. Fixed rules pick the words, so the same race always gives the same debrief.

- **All ten Hayling races build.** Race 6 uses our own start time, because its course file is wrong.
- **Race 1 answers 46 of the 49 questions.** The others say what is missing.
- **All ten pass the lineage check:** every answer can be followed back to its source.
- **How sure** is High, Medium or Low by a rule the owner approved. He has not read through the answers yet.
- **Most of it is in `main`** (`73e95c3`). The last changes are on `debrief-build/claude`: tracks read once, Race 6 and the hotspots page.

## Read these

| Page | What it is |
|---|---|
| [NEXT.md](NEXT.md) | What to do next, and what waits for the owner |
| [REBUILD.md](REBUILD.md) | How to get back here, step by step |
| [TUTORIAL.md](TUTORIAL.md) | From tracks to a debrief, with one answer followed back to the water |
| [dashboard.html](dashboard.html) | Races, answers, lineage and tasks on one page. Download it to see it |
| [DECISIONS.md](DECISIONS.md) | What the owner decided, in one list |
| [ALIGNMENT.md](ALIGNMENT.md) | Do the requirements, specification, tasks and code agree? |
| [RESULTS.md](RESULTS.md) | What the debrief says for each race, to check a rebuild |
| [LIMITS.md](LIMITS.md) | Every setting that shapes an answer |

## The project documents, as they were tonight

| Document | |
|---|---|
| [Requirements](plan/requirements.md) | What the debrief must tell the crew |
| [Specification](plan/specification.md) | What it must follow, and how each question is worked out |
| [Tasks](plan/tasks.md) | 69 tickets with their status |
| [Handoff](plan/handoff.md) | Where things stand, for whoever picks it up |
| [Work log](plan/work-log.md) | What was done, in order |
| [Research](plan/research.md) | Competitors, polars, wind and tide, and where each requirement came from |
| [Polars](plan/polars/README.md) | The Hayling target method, its limits, and the reference cards |
| [Interview notes](plan/debrief-interview-notes.md) | How the questions were reached |
| [Evidence](plan/validation) | How each measurement was checked |
| [Rules for anyone working on it](AGENTS.md) | |

This folder is a copy for the record. The live documents are in `plan/`, and those are the ones to change. Links from the older documents into the code do not work from here.
