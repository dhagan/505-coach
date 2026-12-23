# 505 Coach — chronological work log
Append entries for every substantive work session, including investigations, decisions, changes, failed attempts, validation evidence and remaining tasks. This is distinct from the handoff (current state) and Git history (code changes). Record actual outcomes, not intended outcomes. Never include credentials or raw private tracks.

## 2026-12-23 — reconstructed initial history
This section is reconstructed from the conversation and known commits; it is not a complete verbatim historical log.

| Work | Outcome / evidence |
|---|---|
| Established independent coaching project | Private dhagan/505-coach; Hayling VPP remains source of data and candidate methods |
| Architecture alternatives | cf8421b: nested JSON, relational, graph and hybrid candidates |
| Developer dashboard | ce88134: initial HTML |
| Competitive investigation | 4a3a30e, a9c36b8: candidate competitor evidence; source verification outstanding |
| Final analysis | b780e0a: product priorities |
| Prototype acceptance | 2e1af1e: validation scenarios |
| Requirements refinement | 4d13a9b: R01–R10; a2ff73f dashboard update |
| Documentation publication | 9ccbf64, 8c00dfd: decisions page and attempted navigation; owner later chose Wiki; Wiki write not available |
| GPS normalization | 3e434fa: implementation; 61a9b82: synthetic tests; execution not verified |
| Consolidation | PR 1 merged successfully at 5a27d41; architecture and ingestion branches subsequently confirmed zero commits ahead of main |
| Agent guidance | ef79cc9: AGENTS.md |
| Handoff refresh | a931660; architecture decision register 6b05370 |
| Source investigation | Located Race 1 USA-9252 compressed KML; UTF-8 fetch failed, base64 fetch succeeded, blob 88cd4ed83deaef067f8d6284ded4b1b2928dc23a; decompression not verified |
| KML feature | prototype/kml-adapter: 3c61fb8 adapter, ce56f0e tests, 45ad99d inspection CLI; not merged or executed |
| Owner workflow decision | Feature branches retained; merge validated work into main |
| Richer handoff | f009d92: product journey, data flow, storage experiment, risks, reproduction and reading map |
| Work logging | Owner requested ongoing detailed file log; this file established |

## Next work
Execute committed tests, inspect real compressed KML, validate hashes/counts and actual timestamp layout, document failures and fixes, then merge validated adapter. Wiki synchronization remains outstanding.

## Entry format
Date/time (with zone if known); objective; actions and files; findings and evidence; decisions and rationale; failed attempts; tests actually executed; branch/commit; next action. Mark unknowns explicitly. Append even when an investigation produces no code changes.

## 2026-12-23 — subsequent work
- 3bd6a42: mandatory logging in AGENTS.md.
- 3ab3faf: plan/tasks.md created with T01–T19.
- 241fce3: concise normative specification; 102316b: explicit overall top-15, race-specific and individual benchmarks.
- 9a55309 and bde6cfd on prototype/kml-adapter: nonadjacent source records now suppress motion metrics; regression test added. Execution remains unverified.
- Owner approved independent parallel workstreams: ingestion T02–T05; specification T01; fleet/results T06; UI design R01. Analytics implementation depends on validated observations. No continuous background execution confirmed.
