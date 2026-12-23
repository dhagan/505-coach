# 505 Coach — living handoff
## Owner decisions
Independent coaching application; main branch only; Wiki preferred over Pages; no public deployment requested now. One-race prototype before regatta expansion. Readable generated event graph and auditable evidence are existing requirements.
## Current checkpoint
Architecture and prototype merged into main at 5a27d41d919364517fb0fbad485a1369287471cd. coach/ingest.py normalizes UTC, validates coordinates, sorts, deduplicates, computes spherical ground distance and suppresses speed across gaps. tests/test_ingest.py contains synthetic regression tests; execution of committed suite not independently verified. No real race ingestion or event graph implemented yet.
## Source and contracts
Private dhagan/hayling-vpp contains original compressed KML tracks according to owner; exact paths, bytes, race coverage and KML structure not yet verified. Start with race 1, boat 9252 and fleet. Preserve source hash and ordinal; inventory missing boats, gaps, rejected records. Official overall top 15 and separate published race cohort; race cohort size unresolved. See architecture-draft.md for contract fields and R01–R10.
## Next executable work
1. Run committed unit suite and record actual output.
2. Locate raw .kml.gz files and inspect actual KML structure; build adapter and fixture matching observed structure.
3. Ingest race 1, report counts, coverage, gaps and speed plausibility; retain original provenance.
4. Generate synchronized replay and readable event graph; validate gate, legs, tacks, gybes and roundings against manual examples.
5. Compare storage alternatives on identical inputs, then implement benchmark and loss accounting.
6. Update developer tutorial with dependency diagram, schema versions, test evidence and change-impact example.
## Research and decisions
See competitive-review.md, competitive-evidence-2.md, final-analysis.md, architecture-draft.md and prototype-acceptance.md. Competitor capabilities are vendor claims, not measured superiority. GPS wind inference, gap analysis and AI coaching are not unique. Moving-gate competitor support unknown. Video deferred. Wiki publishing not available through current connector; docs/index.html and docs/decisions.html retained as repository artifacts.
