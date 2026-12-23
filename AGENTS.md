# Agent operating instructions
Work directly on main per owner direction. Keep repository private unless owner explicitly changes visibility. Use Wiki for human documentation; maintain versioned Markdown in repository as canonical source until Wiki sync is available.
## Mission
Build an independent same-day 505 GPS coaching application, not a rewrite of Hayling VPP. Use original .kml.gz fleet tracks from the private legacy repository; inventory and hash inputs before processing. Do not copy raw tracks or credentials into public artifacts.
## Engineering
Separate source adapters, normalized fixes, course/gate inference, events/wind, metrics, evidence and UI. Preserve source ordinals, UTC, units, null reasons, confidence and method versions. Human-readable event graph is an existing acceptance requirement. Evaluate JSON versus relational/Parquet representations on identical inputs; do not introduce a graph database without evidence.
## Domain rules
Boat 9252; official published overall top 15 and separate race-result cohort; race cohort size unresolved. Verify rabbit assignment against event rules and actual track. One empirical polar; GPS alone does not identify true wind speed, heading or current. Distinguish VMC and VMG. Compare maneuver entry, execution and recovery, reconcile losses without double counting. Coaching questions must not infer intent.
## Workflow
Read plan/handoff.md, plan/architecture-draft.md, plan/prototype-acceptance.md and competitive research before edits. Run python -m unittest discover -s tests -v. Report actual results, not expected results. Keep fixtures small and readable, then validate race 1 against raw tracks. Update handoff with commit, tests, blockers and next executable step. Never claim unattended work, deployment or Wiki sync without confirmation.

## Mandatory work log
Append every substantive work session to [plan/work-log.md](plan/work-log.md), including research, failed attempts, decisions, code changes, exact test outcomes, branch/commit and next steps. Keep the log chronological and distinguish verified facts from hypotheses. Owner approved feature branches with validated merges into main; this supersedes earlier direct-main-only guidance.
