# 505 Optimization — session handoff
Updated December 23, 2026 (Hawaii time).

## Objective
Maximize actionable coaching from limited environmental data, using Doug's boat 9252 at the Hayling Island 505 World Championship as the proving case. Determine where ground was lost, how much, to whom, and likely causes; prioritize coaching interventions by potential race impact.

## Working agreement
Research broadly and deeply before design decisions. Then grill Doug rigorously, one question at a time; challenge assumptions and explore alternatives. Planning only, no implementation. Repository is read-only except for this explicitly authorized handoff branch and handoff documentation. Never modify main or merge without explicit authorization.

## Inputs and limitations
GPS fleet tracks, current predictions, some wind readings but no on-course wind measurements. Explore fleet-derived wind shifts and spatial wind reconstruction. Separate measured facts, inferred causes, and unidentifiable causes; quantify uncertainty. Fleet coverage and sampling quality remain to be verified.

## Research agenda
Benchmark Njord Analytics and SailViewer, verifying actual features from primary sources, including fleet comparison, starts, maneuver losses, polars, wind reconstruction and coaching interfaces. Survey academic and commercial sailing analytics, Olympic and professional sailing, VPP, tactics, stochastic wind/current estimation, and transferable methods from motorsport telemetry and other sports. Do not assume earlier verbal product claims are verified.

## Repository status
Confirmed access to private dhagan/hayling-vpp, default branch main. Root listing confirms analyze-race-v2, race-analysis-tractrac, tractrac, vpp-from-tractrac, plan, and VPP research documents. Individual datasets and implementation have not yet been inspected in this session. Prior work referenced race index/graph, gate starts, leg segmentation, maneuvers and loss hotspots; verify current implementation rather than assume completion.

## Next steps
1. Read existing research, plans, analysis code and data inventory without modifying them.
2. Verify external research and product capabilities; identify gaps and competing approaches.
3. Define defensible loss metrics: progress relative to comparable nearby boats, leg and intra-leg deltas, maneuver and mark-rounding losses, speed/pointing and tactical contributions, with uncertainty and confounding.
4. Use race 1 leg 4 as a candidate diagnostic case, not a confirmed loss finding.
5. Begin rigorous one-question-at-a-time grilling after research foundation; establish comparator selection, coaching priorities and validation criteria.
6. Keep this handoff current at meaningful checkpoints when working in the session. No autonomous background updates are established.

## Resume instruction
Read this file and continue from the next unresolved step. Do not restart the project or change code. Ask only necessary clarifications. Keep spoken updates calm and concise.

## December 23 checkpoint — expanded requirements
- Target speeds: compare physics VPP, empirical fleet polars, dynamic targets and matched peer benchmarks; quantify uncertainty without on-course wind.
- Maneuvers: distinguish execution and recovery losses, excess maneuver count, tactical timing/location, and mark roundings.
- Rabbit starts: validate existing gate detection, pathfinder reconstruction, individual crossings, speed and acceleration, early/late entry strategy versus execution.
- Route optimization: benchmark stochastic dynamic programming, Monte Carlo, reinforcement learning, neural networks, standalone LLM decisions and LLMs with computational optimizers. Use only information available at decision time for prospective replay; distinguish retrospective counterfactuals. Compare race impact, reliability and coaching value.
- Research leads (not independently verified in this checkpoint): America's Cup stochastic and neural forecasting studies, Olympic 49er/49erFX GPS studies, Paris venue wind modeling, Cornell sailing optimization prototype, Swiss Olympic digital twin, physics-guided graph neural networks for marine wind. Verify primary sources and applicability before claiming results.
- Personal Google Drive scope strictly limited to Personal 505 folder, read-only; access not verified.
- User requests continued research without questions for now; defer grilling until research foundation is ready. Commit handoff updates at meaningful checkpoints, only on this branch. No code edits or merges.
- Status: expanded research agenda captured; deep literature review, actual race analysis, and validation remain unfinished.

## Repository checkpoint — default branch snapshot dd70f52
- Code search confirms `analyze-race-v2/producers/rabbit_gate_start.py` has a moving gate detector accepting rabbit fixes, pin samples and opening/coverage evidence. However viewer README and analysis handoff explicitly describe actual moving gate crossings and first segment as unresolved. Implementation existence is not validation.
- MCP server README documents top-20 finisher ground-speed bins, coverage/provenance and exclusion of first leg due to unresolved start. These are not true-wind or through-water polars.
- `race_pipeline/maneuver_profile.py` and `maneuver_windows.py` already provide pre/during/post windows and conservative estimates; `race-analysis-tractrac/post_race_maneuver_profile.py` also exists. Review and reuse before redesign.
- Source: default-branch GitHub code search excerpts at dd70f52e3bc7a1ba9e2ed90172dd7fdf267b859c. Full implementation review and test execution remain outstanding. No race 1 leg 4 loss confirmed.
- Research time budget: transition to architecture after focused review; investigate remaining gaps on demand. Condition-specific benchmarks are a proposed requirement; external literature citations still need verification.

## Latest requirements and next review (supersedes conflicting earlier proposals)
- Same-day reusable web coaching application; initial development and polar dataset Hayling only, one race first then regatta aggregation. Fleet tracks assumed available. Separate UI, analytics and data contracts.
- One empirical polar diagram; no physics VPP or separate stretch target. Loss analysis is also core. Overall leading 10–20 boats selected from published regatta results, plus race-specific benchmark from published race results; exact cohort size remains open. Match sail numbers to tracks; do not select solely from GPS.
- Coaching: likely headed tack, speed/pointing and bow-down tradeoffs, tacks and gybes (entry/execution/recovery), mark rounding losses versus leading competitors. Ask debrief questions rather than infer intent. Experimental fleet-derived wind shifts; remote stations context only. Rabbit candidate seeded by prior race result and verified by track; assignment rule must be verified.
- Existing repo provides tracks, requirements and candidate algorithms/specifications; evaluate independently, no wholesale reuse. Compare existing event graph and lookup spec against alternatives. Human-readable inspectable event/wind structures; JSON, Parquet, DuckDB, Xarray and Python are candidates, not decisions.
- Required living developer dashboard/tutorial: component and data flow, build stages, schemas, dependencies, tests, artifact lineage, change impact and reproducible walkthrough for changing a specification months later.
## Next review backlog (planning only)
1. Inventory tracks, published standings and race/rabbit rules; identify gaps.
2. Review existing event graph and lookup specs, benchmark competing data representations and analytics stacks against concrete coaching queries.
3. Compare external product methods and evidence; define empirical polar and loss metrics, wind inference and uncertainty contracts.
4. Draft architecture options, component boundaries, artifact schemas and dependency graph; propose a reproducible build/test dashboard and tutorial.
5. Define one-race acceptance tests and validation, then present architecture and task breakdown for Doug's review before implementation.
Status: requirements checkpoint; architecture, product research and implementation not complete. No code changes authorized.
