# Architecture review — pending

Compare existing event graph and lookup contracts against relational events, indexed time series and graph alternatives. Evaluate JSON, Parquet, DuckDB, Xarray and other candidates against coaching queries, readability, reproducibility and performance.

Proposed logical flow (not selected architecture): source inventory → normalized observations → event and environmental inference → empirical polar and benchmark analysis → coaching evidence → report. Each stage must expose inspectable artifacts, provenance, uncertainty and tests.

Review gates: data inventory; analytical methods; architecture alternatives and diagram; one-race validation; developer build dashboard and tutorial; owner approval before implementation.

Open questions: benchmark cohort sizes, rabbit assignment rule, wind identifiability, storage and execution platform. No tests or implementation yet.

## Decision register and review evidence
| Decision | Rationale | Status | Revisit trigger |
|---|---|---|---|
| Independent application | Coaching workflow drives design, legacy is evidence only | Owner approved | New requirements |
| Hybrid readable exports and analytical tables | Human inspection plus fleet joins | Candidate | Benchmark against nested JSON on race 1 |
| No graph database initially | Relationships can use stable IDs | Candidate | Measured query or maintenance bottleneck |
| GPS-only baseline | Original fleet tracks available; richer instruments optional | Approved scope | Additional sensor availability |
| Wind inference with uncertainty | GPS cannot uniquely resolve wind speed/current | Required | Independent wind validation |
| Official top 15 overall | Avoid GPS-derived selection bias | Approved | Owner changes cohort |
| Main and Wiki | Simplify collaboration and documentation | Owner directed | Wiki availability |

## Review checklist
For each alternative record correctness, human readability, query complexity, runtime, memory, artifact size and lineage. Require measured results before final storage decision. Review race 1 gate and maneuver labels manually; reconcile leg loss against nonoverlapping segments. Explicitly document missing tracks and unknown wind. No measured comparison or real-race validation yet.

## Traceability
R01–R10 and contract fields: architecture-draft.md. Competitor evidence: competitive-review.md and competitive-evidence-2.md. Test scenarios: prototype-acceptance.md. Current state and next executable steps: handoff.md. Agent rules: ../AGENTS.md.
