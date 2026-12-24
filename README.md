# 505 Coach

Fleet GPS-based sailing coaching. Incremental one-race prototype authorized; validation is in progress. The private development branch has verified ingestion and fleet reconciliation tests and private fleet inspection; no full race analytics or deployment yet.

## See it running

Double-click `view.cmd`, or run `python -m coach.viewer --open`. It opens a home page with the results screen, developer dashboard, track replay and every evidence document. Keep its window open while you browse. It is served to this computer only.

The pages themselves are built separately into `.private/` and are never committed. The home page says when each was built and which branch it came from.

- [Requirements and handoff](plan/handoff.md)
- [Architecture review](plan/architecture-review.md)
- [Public dashboard source](docs/index.html)

Keep private tracks, unpublished results and credentials outside docs/. Technology choices remain provisional.

- [Task backlog](plan/tasks.md)
- [Results pages plan](plan/results-pages.md)
- [Analysis gap review](plan/analysis-gap-review.md)
- [Requirements traceability](plan/traceability.md)
- [Specification](plan/specification.md)
- [Chronological work log](plan/work-log.md)
- [Private Race 1 ingestion evidence](plan/validation/race1-9252.md)

- [Private Race 1 fleet inventory and standings evidence](plan/validation/race1-fleet.md)

- [Private observation-storage benchmark evidence](plan/validation/storage-observation-benchmark.md)

- [Private synchronized replay contract and instructions](plan/validation/replay.md)

- [Private tracked gate / ten-race opening regression](plan/validation/gate-regression.md)
