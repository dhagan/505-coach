# 505 Coach: research history, sources and requirements provenance

Audit date: 2026-12-25. Scope: 505-coach (17 branch heads, 259 unique reachable commits, 102 distinct Markdown blobs reviewed), hayling-vpp (three branch heads, 55 unique commits and 96 Markdown blob versions at the prior audit), and 505-analysis (four commits and four Markdown documents). The previous upstream report is preserved in [Hayling VPP research.md](https://github.com/dhagan/hayling-vpp/blob/d6b490d25b72ca0ddfa3910ef9506a4dfc017db5/research.md) and reproduced as an archival appendix below. The evidence is Git snapshots, work logs, handoffs and recovered prior-session context, not a complete export of every private ChatGPT/Codex/Claude session. This is provenance, not a new requirements specification. No source data, code or locked decisions are modified.

## 1. Start here: sources and what we know

The original goal was a defensible 505 VPP and polar. The team's evidence progressed from other class research and theoretical methods, to real TracTrac fleets, to race analysis, to a greenfield coaching product. The first competitive audit was overly broad; the later 38-help-page audit exposed missing basic metrics. The following distinguishes source inspected, lead only, implementation experiment, and validated observation. Vendor documentation is not independently validated performance.

### 1.1 Commercial analytics and coaching

| Product | Historic finding / relevance | Evidence |
|---|---|---|
| Njord Analytics | GPS and instrument import, linked charts, fleet ranks, before/after maneuver loss methods, wind inference conditional on steady courses, optional instrument wind, empirical targets, AI-assisted questions | [Analytics](https://www.sailnjord.com/analytics/), [AI](https://www.sailnjord.com/), [wind](https://app.sailnjord.com/help/analytics/adding-wind-data/), [maneuvers](https://app.sailnjord.com/help/analytics/maneuvers/), [data sources](https://www.sailnjord.com/data-sources/) |
| SailViewer | Equal-progress comparison on wind-axis beats/runs and mark distance on offsets, approximate rounding comparisons and missing support; maneuver losses, aligned track overlays, filters and start statistics | [Product](https://ib-sailing.com/sailviewer/), [graph](https://ib-sailing.com/sailviewer/help/graph/), [track](https://ib-sailing.com/sailviewer/help/track/) |
| SAP Sailing Analytics | Open-source GPS ranks, maneuver counts, bearings and speeds, wind source selection; vendor reports ML wind fallback trained on approximately 12 million maneuvers, lower confidence than sensors | [Docs](https://docs.sapsailing.com/), [release notes](https://www.sapsailing.com/release_notes_admin.html), [wind API](https://dev.sapsailing.com/sailingserver/webservices/api/v1/raceWindGetDoc.html) |
| OutSail | Coach workflow, reference boat, gaps, VMG/speed/angle, tacks/gybes, synchronized video | [OutSail](https://outsail.pro/) |
| SailSix | Tack-based fleet wind, shifts, laylines, VMC, tack recovery, fixed-line start metrics | [SailSix](https://sailsix.com/) |
| RaceQs | Race replay, handling comparison | [Race analytics](https://raceqs.com/race-analytics/) |
| TackTracker | Fleet replay and leg metrics | [Analysis](https://tacktracker.com/web/solution/analysis) |
| TracTrac | Actual fleet source: whole-track KML and unofficial control split exports | [TracTrac](https://www.tractrac.com/) |
| Kwindoo, Vakaros, Sailmon | Tracking or instrument-oriented comparisons; GPS-only parity not established | [Kwindoo](https://kwindoo.com/), [Vakaros](https://www.vakaros.com/pages/race-tracking), [Sailmon](https://sailmon.com/) |
| SailFrames | Race and maneuver presentation; separate source implementation not independently established | [SailFrames](https://sailframes.com/) |

No hands-on cross-product accuracy or time-to-debrief comparison was recovered. No verified market exclusivity of rabbit gates, GPS wind inference, gap analysis or AI coaching. Moving-gate support in competitors remains unverified.

### 1.2 Olympic, America's Cup, other classes and academic research

The [architecture-review handoff](https://github.com/dhagan/505-coach/blob/8c00dfd828832daf88018241e6944db5bf8257c0/plan/handoff.md) explicitly lists America's Cup stochastic/neural forecasting, Olympic 49er/49erFX GPS studies, Paris venue wind modeling, Cornell sailing optimization prototype, Swiss Olympic digital twin and physics-guided graph neural networks for marine wind as **leads not independently verified**. Exact titles, DOI, data and results are missing from that checkpoint. Do not invent or assert completed research. They should be specifically recovered and validated in a later literature audit.

| Reference | Actual recovered evidence |
|---|---|
| [49er tracking](https://49er.org/tracking/), [Paris 2024 tracking](https://paris2024.sailing.org/tracking/) | Class/Olympic track discovery; no downloadable raw archive obtained |
| [49er 2018 .pol](https://madinstro.net/rg/polars/POL/rg_49er_2018.pol), [2020 .pol](https://madinstro.net/rg/polars/POL/rg_49er_2020.pol) | 37 angle rows by 15 wind speeds; units/lineage not validated; corresponding spreadsheets game-derived |
| [Masuyama & Ogihara, Science of the 470 Sailing Performance, 2020](https://doi.org/10.5957/jst.2020.5.1.20) | Genuine article metadata/abstract; no full text or numeric polar verified |
| [Flying Dutchman class](https://www.sailifdco.com/flying-dutchman/), [equipment review](https://www.sailifdco.com/fd-equipment-review-2011/) | Rig/hull reference, no numeric verified polar |
| [Tactical Sailing](https://www.tacticalsailing.com/en/games-tips/boats), [Seapilot](https://www.seapilot.com/features/polars/index.html), [BLUR](https://www.blur.se/boats/), [SailGrib](https://sailgrib.com/en/apps/sailgrib-wr/aide/routing/choose-your-boat-polar-in-the-400-polars-included/) | Simulator/context and polar library leads, no validated 505 matrix |
| [Dane Hull and other primary-source leads](https://github.com/dhagan/hayling-vpp/blob/main/vpp-from-470-49er/DOWNLOADS.md) | Upstream audit records each access status; no claim that these transfer directly to 505 |

Supporting documents: [downloads](https://github.com/dhagan/hayling-vpp/blob/main/vpp-from-470-49er/DOWNLOADS.md), [transfer method](https://github.com/dhagan/hayling-vpp/blob/main/vpp-from-470-49er/TRANSFER_METHOD.md), [work log](https://github.com/dhagan/hayling-vpp/blob/main/vpp-from-470-49er/WORK_LOG.md), [status](https://github.com/dhagan/hayling-vpp/blob/main/vpp-from-470-49er/STATUS_SUMMARY.md). The detailed upstream appendix also inventories XGSail, HROsailing, Goli VKX Tack/Gybe Analyser, MattyResearch SailAnalyser, 7seas-telemetrics, GPS interpolation research, other Python and R repositories and SailGP Data Challenge. The last is a question-bearing notebook, not a completed implementation. See [GitHub survey](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/docs/copilot%20brainstorm/GitHub%20research.md).

## 2. Actual competitive research records

These four recovered records are reproduced below for the complete available source URLs, feature matrix and gaps. They supersede the upstream report's earlier statement that a Njord source audit could not be recovered.

### Record: [plan/competitive-review.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/competitive-review.md)

#### Competitive product review — initial evidence, 2026-12-23

505 Coach is a greenfield coaching product. Hayling VPP is a data and research source, not the architecture baseline. Competitive review is required before architecture approval.

| Capability | Njord Analytics | SailViewer | 505 Coach implication |
|---|---|---|---|
| Workflow | Browser upload, automatic race/leg detection, sharing | Imported logs, synchronized analysis workspace | Same-day upload to evidence-led debrief |
| Replay | Linked map, charts and statistics | Linked track, table, graph, polar | Shared selection and time cursor |
| Maneuvers | Aligned tacks/gybes, ranked losses, multiple loss methods | Tack, gybe and rounding tracks and recovery | Compare entry, execution, recovery; validate loss definitions |
| Fleet | Leg ranks, distance, speed, pairwise directional gains | Leg comparison, progress lines, time to leader | Official top-15 cohort plus race cohort; show gaps and uncertainty |
| Wind | Direction inferred from typical sailing angles; optional weather or instrument data | Wind-aware progress and analysis | Test fleet inference, separate measured and inferred channels |
| Polar | Empirical targets, season history, exports | Speed/angle/VMG views | One empirical polar; do not claim true wind speed from GPS alone |
| Coaching | Shared reports, linked video product | Evidence workspace for debrief | Test evidence-ranked questions and actionable loss summaries as differentiation; absence of competing automation not established |

## Data limitations
Njord supports GPS-only formats as well as rich instrument logs and fleet tracking. Its wind guide explicitly warns that inferred direction is less reliable in variable/light wind and reaching; some target comparisons require wind speed. GPS can measure ground progress, not independently resolve heading, water speed, heel, current, rudder angle or true wind speed. SailViewer documents approximate time-to-leader near marks and missing comparable points. Do not conflate these with measured losses.

## New product requirements proposed for review
Linked map/chart selection; comparable-progress gap chart in seconds/metres/boat lengths; explicit missing support; maneuver overlays; source-linked evidence; manual corrections to inferred events/wind; separate fixed-line and moving rabbit start models. Prioritize a short ranked debrief with evidence drill-down rather than merely a generic analysis workspace. No implementation approval.

## Evidence
- https://www.sailnjord.com/analytics/
- https://app.sailnjord.com/help/analytics/adding-wind-data/
- https://www.sailnjord.com/data-sources/
- https://ib-sailing.com/sailviewer/
- https://ib-sailing.com/sailviewer/help/graph/
- https://ib-sailing.com/sailviewer/help/track/
- https://ib-sailing.com/ (vendor reports use by all Paris 2024 mixed 470 medal crews)

Limitations: vendor documentation only, no hands-on testing; professional systems beyond these two and exact SailViewer sensor/wind requirements remain to be investigated. No claims of unique features or comparative accuracy yet.


### Record: [plan/competitive-evidence-2.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/competitive-evidence-2.md)

#### Competitive evidence update
Primary vendor documentation reviewed:
- SAP https://docs.sapsailing.com/ — Apache 2.0 platform, GPS rankings, speed, maneuvers and bearings. Java/OSGi, MongoDB, GWT, RabbitMQ: useful reference, not a proposed stack.
- https://www.sapsailing.com/release_notes_admin.html — maneuver-based ML wind direction AND speed fallback trained on approximately 12 million maneuvers; deliberately low confidence relative to actual sensors. Investigate transferability to 505s; not proof GPS uniquely identifies wind speed.
- https://dev.sapsailing.com/sailingserver/webservices/api/v1/raceWindGetDoc.html — explicit wind source selection and export permissions. Adopt source provenance concept.
- https://outsail.pro/ — professional coach workflow, leader/selected boat benchmark, time and distance gaps, leg-level VMG/speed/angle, maneuver loss/duration/exit speed, synchronized video, GPX and instrument imports. Direct competitor; gap analysis is not unique.
- https://sailsix.com/ — GPS fleet tack-based wind inference, shift tracking, laylines, VMC, tack recovery, distance gauges and fixed-line start metrics. Direct competitor; GPS-only wind inference is not unique.
## Requirements impact
Add VMC-to-mark alongside wind-relative VMG, user-selectable comparison boat alongside official cohorts, explicit wind source/confidence, linked time/distance gap views. Investigate video synchronization as later optional feature. Test moving rabbit gate support; no evidence above establishes competitor support or absence. Differentiate through validated 505-specific workflow and evidence quality, not generic feature claims.
## Limitations
Vendor claims verified in public documentation, no hands-on tests or algorithm accuracy measurements. No final superiority claim. Further source-code review of SAP wind estimation and controlled one-race comparisons remain open.


## Revalidation — 2026-12-23
- [Njord Adding Wind Data](https://app.sailnjord.com/help/analytics/adding-wind-data/): vendor documentation distinguishes direction needed for angle/VMG and race/maneuver analysis from wind speed needed for some performance-target comparisons. Direction inference is best supported by clean steady upwind/downwind runs and clear turns, less reliable in light/variable wind or reach-heavy courses. It permits a seed and bounded inference range. R04/R09: confidence, abstention, source/seed, and required-data gating; ground metrics independent of unavailable wind.
- [SailViewer Graph help](https://ib-sailing.com/sailviewer/help/graph/): time-to-leader compares equal progress, using wind-axis progress on windward/leeward legs and next-mark distance on reaches/offsets. The documentation explicitly describes approximate rounding-time-based comparisons near marks in development builds and missing comparable points. R03: record matching method, mark-offset caveat, support and distinguish estimates from direct matched observations; a blank is not necessarily missing GPS. These are vendor-reported features, not an independent accuracy evaluation. T17 remains open for broader verification and hands-on comparison.


### Record: [plan/final-analysis.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/final-analysis.md)

#### Final analysis — working decision record
User authorized incremental development. Competitive evidence must continue to inform requirements.
## Verified competitive findings
- Njord now explicitly advertises AI-assisted questions over start, fleet and maneuver reports: https://www.sailnjord.com/ . Conversational coaching alone is NOT a differentiator.
- Njord documents two maneuver loss methods, fleet leg comparisons and linked views: https://www.sailnjord.com/analytics/ . Its maneuver guide uses configurable exclusion windows and before/after baselines: https://app.sailnjord.com/help/analytics/maneuvers/ .
- Njord wind inference is conditional on clean sailing and typical angles; GPS SOG is less preferred than water speed; wind speed is separately supplied: https://app.sailnjord.com/help/analytics/adding-wind-data/ .
- SAP Sailing Analytics provides open-source GPS fleet analysis, rankings, speeds, maneuvers and bearings: https://docs.sapsailing.com/ . Evaluate its algorithms and license before reuse.
## Product decision
Prioritize 505-specific moving gate analysis, published-results top-15 cohort, auditable GPS-only progress accounting and ranked debrief evidence. These are proposed differentiators, not verified market exclusivity. Do not rebuild Hayling VPP. Separate measured, inferred and unavailable quantities.
## Final evaluation gates
Compare against existing tools using one race and the same inputs where supported. Score event accuracy, loss reconciliation, uncertainty, time to debrief, evidence traceability and user correction workflow. Compare nested JSON and relational/hybrid on identical queries. No measured results yet. Hands-on competitor tests, detailed SAP algorithm review and prototype validation remain outstanding.


### Record: [plan/analysis-gap-review.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/analysis-gap-review.md)

#### Analysis gap review - 2026-12-24

Prompted by the owner: basic sailing measures, such as time on port and starboard, were missing from the backlog and should have come out of the SailViewer and Njord research.

## What went wrong

The earlier review read mostly product overview pages and turned them into ten broad requirements. Individual measures were never listed, so nothing showed that they were missing. "Port" and "starboard" did not appear anywhere as something to measure.

This time the products' own help pages were read: 21 for SailViewer and 17 for Njord. This is what the vendors document. Neither product was tried hands-on, and some pages were read through summaries.

## Coverage before this review

| Measure | SailViewer | Njord | Backlog before | Now |
|---|---|---|---|---|
| Port/starboard split | Progress and VMG per side | Filter and colouring by tack | Missing | T21, T22 |
| Time on each tack as a total | Not found | Not found | Missing | T21 |
| Straight-line speed and VMG, maneuvers removed | Yes, with filters | Yes, with before/after exclusion | Implied by R03 only | T22 |
| Maneuver loss | Metres against a before/after benchmark | Two methods, formulas not public | Phases only (T10b); loss buried in T13a | T23 |
| Entry, minimum and exit speed, turn rate | Yes | Averages before and after | Missing | T23 |
| Port-to-starboard against starboard-to-port turns | Direction column | Not found | Missing | T23 |
| Overlaid maneuver tracks | Yes, mirrored to one side | Line charts aligned at the turn | R05 wording only | T23 |
| Distance sailed per leg | Not found | Yes, per boat | Computed in T10a, not analysed | T24 |
| Ranks and places gained | Leg ranks, best boat in each tenth of a leg | Mark ranks, ranks gained per leg | Missing | T25 |
| Start performance | Gun timing, gap at start, +30 s, +60 s | Line position and rank | Gate geometry only (T09) | T26 |
| Two-boat gain, split by direction | Signed gaps against a reference boat | Forward, sideways and upwind parts | Missing | T30 |
| Best speed held for 5-60 s | Yes | Not found | Missing | T31 |
| Filter by leg type, tack, maneuvers | Yes | Yes | Missing | T32 |
| Several races combined | Start, net and end rank | Aggregate and season database | T19 only | T33 |
| Headers and lifts | Not found as a measure | Map colouring (marketing page) | Shifts only (T11c) | T27 |
| Laylines and overstanding | Not found | Not found | Missing | T28 |
| Final approach to the windward mark | Not found | Not found | Missing | T34, asked for by the owner |
| Left or right side of the course | Not found | Not found | Missing | T29 |

The owner has made headers and lifts (T27) and overstanding (T28) priorities. T27 to T29 come from ordinary race debriefing, not from these two products. The earlier research records that SailSix advertises laylines and shift tracking; that was not rechecked.

## Not possible from GPS alone

Heel, pitch, rudder, leeway, speed through the water and measured true wind. These stay optional (R09).
"Port" and "starboard" are inferred from which of the fleet's two courses a boat is on, so they need a two-sided leg and must say "unknown" elsewhere.

## Sources

- https://ib-sailing.com/sailviewer/help/table/ , /values/ , /filters/ , /maneuver-loss/ , /maneuvers-list/ , /maneuvers-track/ , /segments/ , /start/ , /track/ , /graph/
- https://app.sailnjord.com/help/analytics/visualizations/statistics/ , /visualizations/maneuvers/ , /visualizations/fleet-race/ , /aggregate/ , /maneuvers/ , /performance-database/
- https://www.sailnjord.com/analytics/


## 3. How the requirements were reached

- Dec 23: greenfield 505 Coach separated from Hayling VPP (data/research, not architecture). Original R01–R10 derived broad competitor findings; traceability and acceptance gates established. [Architecture draft](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/architecture-draft.md), [traceability](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/traceability.md), [prototype acceptance](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/prototype-acceptance.md).
- Dec 24: product-level review missed ordinary sailing measures. Owner identified port/starboard; detailed review of 21 SailViewer and 17 Njord help pages added R11 and T21–T34. Headers/lifts and overstanding prioritized by owner; top of cone specifically requested. This is evidence of requirements omission and correction, not competitor uniqueness.
- Dec 24–25: Race 1 and multi-race experiments established what can and cannot be measured. Owner emphasized concrete boat-park debrief, not metric dumping.
- Dec 25: draft questions, five buckets and deterministic specification; [first interview notes](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/debrief-interview-notes.md) are historical, not normative; [work log](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/work-log.md) details the decisions. Both interview branches share history through the Claude interview; ChatGPT then started a fresh interview, preserving five original sections. [ChatGPT start](https://github.com/dhagan/505-coach/commit/c95d7357d956f32a5c8b49dda5fccc55b9718f7c), [five sections](https://github.com/dhagan/505-coach/commit/678e6e73ad27d1936645c61c641b1fe765a265ea). The current requirements copy is not evidence of a completed second interview.
- Decisions removed/revised during interview: mistakes-first draft replaced by balanced wording; proposed three-part mistake test and good/OK/bad threshold removed; percentage-based confidence rejected as untested, replaced by qualitative levels; both top-15 groups distinct (not just three leaders). No double-counting remains an implementation requirement in T41, though not a standalone top-level rule.
- Current authoritative documents: [requirements](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/requirements.md), [ChatGPT independent starting copy](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/requirements.chatgpt.md), [specification](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/specification.md), [tasks](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/tasks.md). The two requirements copies are identical at this snapshot. Prior broad scope remains in [specification archive](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/specification-archive.md); dashboard, tutorial, two-boat comparison, held speed, filters, polar and best possible route are set aside for now.

### 3.1 Requirements (exact source snapshot)

#### Debrief requirements

> **What worked? What didn't work? And how do we fix it?**

## Sections

**S1 R: Result.** How did we do?  
**S2 L: Leaders.** What did the leaders do?  
**S3 C: Conditions.** What were the wind and tide doing?  
**S4 E: Errors.** Where were our mistakes?  
**S5 H: Habits.** What do we keep getting wrong?  

Short, in boat park language. The code measures the tracks and fixed rules pick the words, so the same race always gives the same debrief. Where no rule fits it says "not enough data".

## How it works

Debrief analysis is derived by track analysis, not AI.

| Question | Answer | How we know | How sure |
|---|---|---|---|
| Did we gybe too much? | Yes, 3 to their 1 | Counted from the tracks | High |

*Example only. How sure is High, Medium, Low, or Not enough data.*

### S1 R: Result. How did we do?

How it went, leg by leg. One short line each.

**R1** Result: place and time behind winner, then place and gap at each mark  
**R2** Start  
**R3** First two minutes  
**R4** First beat  
**R5** Top of the cone  
**R6** Mark roundings  
**R7** Upwind  
**R8** Downwind  
**R9** Maneuvers: our tacks and gybes  

### S2 L: Leaders. What did the leaders do?

**L1** Did they gate early or late?  
**L2** Which side did they go?  
**L3** Where did they make their gains?  
**L4** How did they play the top of the cone?  
**L5** How many tacks and gybes did they do?  
**L6** Which gate did they take?  
**L7** Did they go the same way on the second beat as the first?  

L6 is the downwind gate only: its left or right mark, not the start gate.

### S3 C: Conditions. What were the wind and tide doing?

**C1** How windy was it, and did it build or drop?  
**C2** Where was the wind from, and did it shift?  
**C3** Which side had more wind?  
**C4** What was the tide doing, and which side did it help?  

### S4 E: Errors. Where were our mistakes?

In race order, the same as S1.

**Start**

**E1** Were we late, or slow through the gate?  

**First two minutes**

**E2** Did we get rolled?  
**E3** Did we have to tack away early?  

**Beats**

**E4** Did we sail the headers?  
**E5** Did we tack too much?  
**E6** Did we bang a corner?  
**E7** Were we too low, or pinching?  

**Top of the cone**

**E8** Did we overstand?  
**E9** Did we come in with extra tacks to do?  

**Marks**

**E10** Were we wide in or slow out?  
**E11** Did we take the wrong gate?  

**Runs**

**E12** Were we too high or too low?  
**E13** Did we gybe too much?  
**E14** Did we go the wrong way?  

**Boat handling**

**E15** Did we have any slow tacks or gybes?  

**To finish**

**E16** Which mistake hurt most?  
**E17** How do we fix it?  

### S5 H: Habits. What do we keep getting wrong?

Across all our races.

**H1** Which mistakes keep coming back?  
**H2** Which one costs us the most?  
**H3** Are we getting better or worse at it?  
**H4** What do we do well every time?  
**H5** What should we practice next?

How each question is worked out: [specification](specification.md). The work to build it: [tasks](tasks.md).


### 3.2 Specification (exact source snapshot; not a proposed edit)

#### Debrief specification

1. No AI. Deterministic. The words come from templates.
2. Answers go in a summary table, as shown in the [requirements](requirements.md): **Question, Answer, How we know, How sure**.
3. **How sure** is High, Medium, Low, or Not enough data.
4. Boat park wording.
5. Hotspots on the track: the places where we gained or lost. *Maybe*
6. The leaders are the top 15 in each race and the top 15 in the final results. Keep the two apart, and say how many had tracks.
7. In general, state gains and losses in boat lengths, not time. One boat length is 5.05 m.
8. These are gate starts.
9. The JSON track event graph stays as it is, readable by a person. The debrief only reads it.
10. JSON for now. No graph database without evidence we need one.
11. Every number traces back to its track points.
12. Original tracks stay untouched and private. Never measure across a GPS gap.
13. GPS only. Speed is over the ground. Say if progress is upwind or toward the mark.
14. A tack or gybe counts from the way in to the way out.
15. Say where the wind came from: measured, modeled or estimated.
16. Same-day debrief.
17. An inverted race is one where five or more of the leaders finished more than ten places below their average. It still gets a debrief, but doesn't count in the final mistakes.

## Decisions

- Our boat is USA 9252.
- Overstanding under 10 seconds doesn't count. *Proposed*
- Top of the cone is the last 300 m. *Proposed*

## How each question is worked out

*Locked by the owner, 2026-12-25. Change it only when the owner says so.*

**Ready**: measured, needs its rule and words. **Partly**: some measuring missing. Nothing has been checked by hand yet.

| ID | Question | Measured by | Code | Now | Watch out for |
|---|---|---|---|---|---|
| R1 | Result: place and time behind winner, then place and gap at each mark | Finish place, time behind the winner, place and gap at each mark | `places.py` | Partly | Gaps at each mark are not on the page yet |
| R2 | Start | Seconds after the gate opened, order through it, speed as a share of our own settled speed | `start.py` | Ready |  |
| R3 | First two minutes | Metres gained on the boats that started beside us after 60 and 120 s | `start.py` | Ready |  |
| R4 | First beat | Leg 1 time and places against the group | `legs.py`, `places.py` | Ready | Boats start at different times, so place at Mark 1 leads |
| R5 | Top of the cone | Time and places over the last 300 m, and over the last tenth of the beat measured straight upwind | `topcone.py`, `places.py` | Ready | The straight-upwind figure decides good or bad |
| R6 | Mark roundings | Seconds lost in and out of each mark | `roundings.py` | Ready | One rounding is only good to about 2 s |
| R7 | Upwind | Speed, angle and progress upwind between tacks | `straightline.py` | Ready |  |
| R8 | Downwind | Speed, angle and progress downwind between gybes | `straightline.py` | Ready | Few gybes in one race |
| R9 | Maneuvers: our tacks and gybes | Number of tacks and gybes, and the usual cost of each | `turncost.py` | Ready |  |
| L1 | Did they gate early or late? | Leaders' start times beside ours and the fleet's | `start.py` | Partly | Measured for every boat, not summed up for the leaders |
| L2 | Which side did they go? | Side of the course on each leg, with their tracks drawn over ours as the how we know | `courseside.py`, `gybes.py` | Partly | Tracks are not drawn together |
| L3 | Where did they make their gains? | The tenth of each leg where the leaders gained most on us | `places.py` | Partly | Measured in steps, not summed up |
| L4 | How did they play the top of the cone? | Side they came in from, tacks left to make, time and places from 300 m | `topcone.py` | Partly | Not summed up for the leaders |
| L5 | How many tacks and gybes did they do? | Tacks and gybes on each leg | `tacks.py`, `gybes.py` | Partly | Not summed up for the leaders |
| L6 | Which gate did they take? | Left or right mark of the downwind gate, looking downwind | `gatechoice.py` | Partly | Not summed up for the leaders |
| L7 | Did they go the same way on the second beat as the first? | Side of the course on the first beat against the second | `courseside.py` | Partly | The two beats are not compared |
| C1 | How windy was it, and did it build or drop? | Station wind speed at the start and finish, and the change between | `environment.py` | Not built | Stations are off the course. Say which one |
| C2 | Where was the wind from, and did it shift? | Station direction, and the fleet's own estimate of shifts | `windcheck.py`, `tacks.py` | Partly | If stations and fleet disagree, "can't call it" |
| C3 | Which side had more wind? | No measurement on the course | none | Not built | Expect "can't call it" until there is a better source (T37) |
| C4 | What was the tide doing, and which side did it help? | Tide direction and strength from the archived models, and which side it favoured | `environment.py` | Not built | A model, not a measurement. Say so |
| E1 | Were we late, or slow through the gate? | Seconds behind the group through the gate, and speed at crossing | `start.py` | Ready | Late is not always wrong |
| E2 | Did we get rolled? | Boats that started beside us and were ahead after 120 s | `start.py` | Partly | Measured, but needs its own rule |
| E3 | Did we have to tack away early? | First tack earlier than the group, and what it cost | `start.py` | Partly | GPS shows that we tacked, not that we had to |
| E4 | Did we sail the headers? | Time on headers, by tack | `tacks.py`, `windcheck.py` | Ready | Only where a shift is clear |
| E5 | Did we tack too much? | Tacks on each beat against the group | `tacks.py` | Ready |  |
| E6 | Did we bang a corner? | Reached the edge of the course well before the mark, on the side that lost | `courseside.py`, `laylines.py` | Not built | Needs a limit for "corner" |
| E7 | Were we too low, or pinching? | Angle to the wind against the group, with progress to say if it cost us | `straightline.py` | Partly | Low just after a mark needs its own check |
| E8 | Did we overstand? | Count, time and extra distance past the layline | `laylines.py` | Ready | Short ones left out |
| E9 | Did we come in with extra tacks to do? | Tacks still to make from 300 m, against the group | `topcone.py` | Ready |  |
| E10 | Were we wide in or slow out? | Width in, width out and speed out at each mark, against the group | `roundings.py` | Partly | Widths are measured but have no rule |
| E11 | Did we take the wrong gate? | Whether the other gate mark was worth more | `gatechoice.py` | Partly | Rests on an estimated wind direction |
| E12 | Were we too high or too low? | Angle downwind against the group, with progress | `straightline.py` | Ready |  |
| E13 | Did we gybe too much? | Gybes on each run against the group | `gybes.py` | Ready |  |
| E14 | Did we go the wrong way? | Side of the run, where one side clearly paid | `gybes.py` | Ready | Often neither side clearly paid |
| E15 | Did we have any slow tacks or gybes? | Any tack or gybe well over our own usual cost | `turncost.py` | Ready | One tack is good to about 4 m, one gybe to about 10 m |
| E16 | Which mistake hurt most? | The costliest mistake, in seconds, with nothing counted twice | `timesplit.py` | Not built | Costs overlap today |
| E17 | How do we fix it? | One line of advice for each kind of mistake, from a fixed list | none | Not built | The owner approves the wording |
| H1 | Which mistakes keep coming back? | Measures that go the same way in most races, more often than luck would | `habits.py` | Ready | Races on one day share the wind |
| H2 | Which one costs us the most? | The repeating mistake with the largest usual cost in seconds | `habits.py` | Partly | No cost has repeated often enough yet |
| H3 | Are we getting better or worse at it? | Each repeating mistake over time, race by race | `habits.py` | Not built | Needs more events |
| H4 | What do we do well every time? | Measures where we beat the group in most races | `habits.py` | Partly | Computed the same way, not shown as strengths |
| H5 | What should we practice next? | At most two things, taken from H1 and H2 | `habits.py` | Ready | May say nothing repeats |

Of 42 questions, 19 are ready, 16 partly and 7 not built.

## Done when

- Every question R1 to H5 gives an answer or "not enough data" for Race 1, twice, with identical words.
- The owner has read the Race 1 debrief and agreed or corrected each line.

## Set aside for now

Developer dashboard, tutorial, two-boat comparison, best held speed, filters, polar, and a best possible route. Details are in the [archive](../artifacts/2026-12-30/old-plans/specification-archive.md).


## 4. Empirical and engineering research in 505 Coach

- T06: official [Hayling results](https://www.hisc.co.uk/on-the-water/dinghy-sailing/2026-open-event-results/), [class wrap-up](https://int505.org/blog/2026/07/13/final-wrap-up/), [Sailwave](https://www.sailwave.com/results/hisc/505ClassWorldChampionships.htm); 90 entries, 10 races, 85 numeric Race 1 finish ranks, 4 DNF, 1 DNC. 91 original compressed tracks verified, 2,144,308 bytes. Race 1 USA 9252: 1,816 raw observations, 1,788 unique, 28 duplicates, 14 duplicate UTC groups, 2 reversals, 1,787 chronological edges. Preserve source; no measuring gaps. Two top-15 cohorts, USA 9252 15th Race 1 and 21st overall. [Fleet validation](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-fleet.md).
- T07: JSON vs indexed SQLite vs PyArrow Parquet parity for observation lookup, time-window queries, gap endpoints. SQLite faster/lower memory on measured queries; Parquet smaller. DuckDB event/hybrid benchmark not done; final owner JSON for now. [Benchmark](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/storage-observation-benchmark.md).
- T08: replay real source with synthetic CI. T09 moving gate: [class sailing instructions](https://int505.org/about-the-505/resources-for-organisers/standard-sailing-instructions/), [event NOR](https://sailevent.net/viewdoc.ashx?m=n&v=432#page=3), [notice board](https://sailevent.net/noticeboard/1bb), [class day 1](https://int505.org/blog/2026/07/07/day-1-report/). Race 1 83 candidate starts, 9252 40 seconds after gate opening, order 13/83, 90% own settled speed, +15m at 60s, +30m at 120s vs nine nearby boats; 47m behind leader. Gate geometry not official scoring. R4 9252 likely guard/pathfinder no start/leg 1; R5 and R7 gates missing; Race 6 wrong-date replay caveat. [Gate regression](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/gate-regression.md), [start](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-start.md).
- T10: event graph, candidate turns using COG change 3deg/s over 9s, 40deg magnitude, mark proximity, classify two-sided legs, 12s entry, 95% speed recovery capped 45s, half-open phases, no double-count; merge nearby Mark 1/1A rounding where supported. Thresholds are implementation experiments, not guaranteed nautical truth. [Maneuvers](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-maneuvers.md).
- Leg-number caveat: older Hayling Leg 4 Change2→Mark4 downwind versus Coach interval 4 Gate3→Change2 upwind; Coach interval 5 is that older downwind leg. Use named marks, not bare numbers. Race 1 9252 places 8 Mark1, 6 Mark1A, 10 Gate3, 13 Change2, 15 Mark4, 15 finish. Paired gain differs from absolute ranks. Three places lost in Coach Leg 4 before first tack, no causal attribution to excess tacks. Coach Leg 5 gybe estimated 48m but both places lost later. [Places](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-places.md), [gybes](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-gybes.md).
- T21–T34: port/starboard, separate maneuver-free ground speed, maneuver cost, distance/time decomposition, places, start, shifts, laylines, left/right, two-boat progress, held speed, filters, cross-race habits, top cone. R1 leg 4 slow left drift estimated 8deg across 28 min, only one of five stations agreed; leg 1 unsupported. Overstand threshold 10s proposed, none clear 9252. Course-side benefit not clearly supported. Gate choice 54 left/27 right/1 unknown, 21 comparable pairs neither clearly better. Habit tests 9252 lower on beats 8/9 by 1.2deg, higher on runs 8/9 by 2.6deg; no repeat cost established, correlated weather and multiple measures caveat. [Across races](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/across-races.md), [tacks](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-tacks.md), [laylines](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-laylines.md), [gate choice](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-gatechoice.md).
- T16 developer dashboard and tutorial: status and dependency hashes, test and result links, change impact; threshold 2→4 temporary test changed tacks/shifts, rerun unaffected turncost byte-identical; 52 tests before/after, 1280/390 viewport checks. Historic tests only; not sailor approval. [Dashboard](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/dashboard.md), [tutorial](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/tutorial.md).
- T37 environment: five Solent stations Bramblemet, Cambermet, Chimet (offshore West Pole Beacon, not onshore), Emsmet, Sotonmet; 35 CSV, 9,683 rows, 9,669 valid wind triples; 5-minute cadence, BST assumption. AMM15 91 cells x 192 = 17,472; Open-Meteo 8 x 576 = 4,608; total 22,080 model vectors. No current correction selected in Coach; raw NetCDF decoding pending. [Source inventory](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/environment-source-inventory.md), [Chimet location](https://www.chimet.co.uk/about.aspx).
- T37 further wind discovery: [Ogimet](https://www.ogimet.com/) Thorney 144 hours; [Iowa archive](https://mesonet.agron.iastate.edu/request/download.phtml) Shoreham/Southampton; [Open-Meteo historical forecast API](https://open-meteo.com/en/docs/historical-forecast-api). Model comparison nine race hours: AROME HD 1.5kn/10deg average error vs Chimet, AROME 1.6/13, HARMONIE Denmark 2.1/12, UKV 3/16, ICON-D2 3.7/19, HARMONIE NL 4.8/16, ECMWF 3.6/57; this does not validate wind at each boat or short shifts. [Windguru CBK lead](https://www.windguru.cz/station/418), local race officer wind logs, MIDAS and coastalmonitoring.org require further access/validation. [Wind source search](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/wind-source-search.md).
- Final spec 42 questions: 19 ready for rules/words, 16 partly, 7 not built; none checked by hand. Race 1 repeated identical deterministic text plus owner acceptance is the release gate. This audit is not evidence of released coaching accuracy.

## 5. 505 Coach branch and source ledger

Branch snapshot (not an assertion that all branches have independent histories):

- [debrief-interview/chatgpt](https://github.com/dhagan/505-coach/tree/678e6e73ad27d1936645c61c641b1fe765a265ea) — `678e6e73ad27d1936645c61c641b1fe765a265ea`
- [debrief-interview/claude](https://github.com/dhagan/505-coach/tree/2f1858e21e24c76215e2ebc285436ff3762b6c93) — `2f1858e21e24c76215e2ebc285436ff3762b6c93`
- [docs/debrief-requirements](https://github.com/dhagan/505-coach/tree/1965b6b4e03a4383c6d4dcd79d2e3d68beba501e) — `1965b6b4e03a4383c6d4dcd79d2e3d68beba501e`
- [docs/log-habits-merge](https://github.com/dhagan/505-coach/tree/f5f5fe45454b6b224292c7d9df2534a90247a9c2) — `f5f5fe45454b6b224292c7d9df2534a90247a9c2`
- [feature/habits](https://github.com/dhagan/505-coach/tree/1dc53d8c2c3227dfbfd356250903b7e103f79a52) — `1dc53d8c2c3227dfbfd356250903b7e103f79a52`
- [feature/light-wind-legs](https://github.com/dhagan/505-coach/tree/5e2d9de22f80fd40f8eb19f411661b76e45fcd8f) — `5e2d9de22f80fd40f8eb19f411661b76e45fcd8f`
- [feature/t10a-leg-event-graph](https://github.com/dhagan/505-coach/tree/8f6e44fb764f681ba2903d11af6b01625d73d516) — `8f6e44fb764f681ba2903d11af6b01625d73d516`
- [feature/t21-tacks-headers](https://github.com/dhagan/505-coach/tree/07e872e360bfd9f29b9fa81c68d099b984cf1581) — `07e872e360bfd9f29b9fa81c68d099b984cf1581`
- [feature/t24-time-split](https://github.com/dhagan/505-coach/tree/d0197d19790298ad7b506a47bd7144532921870f) — `d0197d19790298ad7b506a47bd7144532921870f`
- [feature/t25-places](https://github.com/dhagan/505-coach/tree/6f3a8e8abae61a0f49e5a3dd3a1bf05472545a5a) — `6f3a8e8abae61a0f49e5a3dd3a1bf05472545a5a`
- [feature/t27-shifts](https://github.com/dhagan/505-coach/tree/7c77897932f683a176f4462193399c613af80a3c) — `7c77897932f683a176f4462193399c613af80a3c`
- [feature/t36-ci-pages](https://github.com/dhagan/505-coach/tree/c8996de28ddf7ba28de282f815e97fa26117e54f) — `c8996de28ddf7ba28de282f815e97fa26117e54f`
- [fix/mark-times](https://github.com/dhagan/505-coach/tree/51386dd80df64879b28bb608226e7992dc0af3a0) — `51386dd80df64879b28bb608226e7992dc0af3a0`
- [main](https://github.com/dhagan/505-coach/tree/f5f5fe45454b6b224292c7d9df2534a90247a9c2) — `f5f5fe45454b6b224292c7d9df2534a90247a9c2`
- [plan/architecture-review](https://github.com/dhagan/505-coach/tree/8c00dfd828832daf88018241e6944db5bf8257c0) — `8c00dfd828832daf88018241e6944db5bf8257c0`
- [prototype/gps-ingestion](https://github.com/dhagan/505-coach/tree/61a9b82c5b0a07548c7a7e33283b91ae7f06c69f) — `61a9b82c5b0a07548c7a7e33283b91ae7f06c69f`
- [prototype/race1-validation](https://github.com/dhagan/505-coach/tree/324f90fc1d50714ffb51a0847c0c0ba6c4e794b2) — `324f90fc1d50714ffb51a0847c0c0ba6c4e794b2`

### 5.1 Distinct Markdown source versions (102)

| Document at pinned commit | Branch inventoried | Blob |
|---|---|---|
| [AGENTS.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/AGENTS.md) | debrief-interview/chatgpt | `e275e348` |
| [AGENTS.md](https://github.com/dhagan/505-coach/blob/1965b6b4e03a4383c6d4dcd79d2e3d68beba501e/AGENTS.md) | docs/debrief-requirements | `553c6f27` |
| [AGENTS.md](https://github.com/dhagan/505-coach/blob/8f6e44fb764f681ba2903d11af6b01625d73d516/AGENTS.md) | feature/t10a-leg-event-graph | `33fee4fb` |
| [docs/tutorial.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/docs/tutorial.md) | debrief-interview/chatgpt | `82a7ff5e` |
| [plan/analysis-gap-review.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/analysis-gap-review.md) | debrief-interview/chatgpt | `7d88576c` |
| [plan/architecture-draft.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/architecture-draft.md) | debrief-interview/chatgpt | `8f7b8822` |
| [plan/architecture-draft.md](https://github.com/dhagan/505-coach/blob/8c00dfd828832daf88018241e6944db5bf8257c0/plan/architecture-draft.md) | plan/architecture-review | `f59ebb1e` |
| [plan/architecture-review.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/architecture-review.md) | debrief-interview/chatgpt | `909478f7` |
| [plan/architecture-review.md](https://github.com/dhagan/505-coach/blob/8c00dfd828832daf88018241e6944db5bf8257c0/plan/architecture-review.md) | plan/architecture-review | `fefb27ff` |
| [plan/coaching-questions.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/coaching-questions.md) | debrief-interview/chatgpt | `23fd9948` |
| [plan/coaching-questions.md](https://github.com/dhagan/505-coach/blob/5e2d9de22f80fd40f8eb19f411661b76e45fcd8f/plan/coaching-questions.md) | feature/light-wind-legs | `a3954877` |
| [plan/coaching-questions.md](https://github.com/dhagan/505-coach/blob/6f3a8e8abae61a0f49e5a3dd3a1bf05472545a5a/plan/coaching-questions.md) | feature/t25-places | `3e9df007` |
| [plan/coaching-questions.md](https://github.com/dhagan/505-coach/blob/7c77897932f683a176f4462193399c613af80a3c/plan/coaching-questions.md) | feature/t27-shifts | `26455db7` |
| [plan/competitive-evidence-2.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/competitive-evidence-2.md) | debrief-interview/chatgpt | `1035dfd3` |
| [plan/competitive-evidence-2.md](https://github.com/dhagan/505-coach/blob/8c00dfd828832daf88018241e6944db5bf8257c0/plan/competitive-evidence-2.md) | plan/architecture-review | `d68dae22` |
| [plan/competitive-review.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/competitive-review.md) | debrief-interview/chatgpt | `b125166d` |
| [plan/debrief-interview-notes.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/debrief-interview-notes.md) | debrief-interview/chatgpt | `f5cda1d1` |
| [plan/final-analysis.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/final-analysis.md) | debrief-interview/chatgpt | `4848b402` |
| [plan/handoff.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/handoff.md) | debrief-interview/chatgpt | `c5341eb1` |
| [plan/handoff.md](https://github.com/dhagan/505-coach/blob/1dc53d8c2c3227dfbfd356250903b7e103f79a52/plan/handoff.md) | feature/habits | `17a3edad` |
| [plan/handoff.md](https://github.com/dhagan/505-coach/blob/5e2d9de22f80fd40f8eb19f411661b76e45fcd8f/plan/handoff.md) | feature/light-wind-legs | `0ea6d62e` |
| [plan/handoff.md](https://github.com/dhagan/505-coach/blob/8f6e44fb764f681ba2903d11af6b01625d73d516/plan/handoff.md) | feature/t10a-leg-event-graph | `475d62e7` |
| [plan/handoff.md](https://github.com/dhagan/505-coach/blob/07e872e360bfd9f29b9fa81c68d099b984cf1581/plan/handoff.md) | feature/t21-tacks-headers | `9f83a5d0` |
| [plan/handoff.md](https://github.com/dhagan/505-coach/blob/d0197d19790298ad7b506a47bd7144532921870f/plan/handoff.md) | feature/t24-time-split | `d1a20e44` |
| [plan/handoff.md](https://github.com/dhagan/505-coach/blob/7c77897932f683a176f4462193399c613af80a3c/plan/handoff.md) | feature/t27-shifts | `6d4835a1` |
| [plan/handoff.md](https://github.com/dhagan/505-coach/blob/51386dd80df64879b28bb608226e7992dc0af3a0/plan/handoff.md) | fix/mark-times | `7134f9c1` |
| [plan/handoff.md](https://github.com/dhagan/505-coach/blob/8c00dfd828832daf88018241e6944db5bf8257c0/plan/handoff.md) | plan/architecture-review | `1ff8afe0` |
| [plan/handoff.md](https://github.com/dhagan/505-coach/blob/324f90fc1d50714ffb51a0847c0c0ba6c4e794b2/plan/handoff.md) | prototype/race1-validation | `37853188` |
| [plan/prototype-acceptance.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/prototype-acceptance.md) | debrief-interview/chatgpt | `75fb953e` |
| [plan/requirements.chatgpt.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/requirements.chatgpt.md) | debrief-interview/chatgpt | `c109f92f` |
| [plan/requirements.md](https://github.com/dhagan/505-coach/blob/1965b6b4e03a4383c6d4dcd79d2e3d68beba501e/plan/requirements.md) | docs/debrief-requirements | `88c3a003` |
| [plan/results-pages.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/results-pages.md) | debrief-interview/chatgpt | `6dcca47f` |
| [plan/results-pages.md](https://github.com/dhagan/505-coach/blob/07e872e360bfd9f29b9fa81c68d099b984cf1581/plan/results-pages.md) | feature/t21-tacks-headers | `15d0b3da` |
| [plan/specification-archive.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/specification-archive.md) | debrief-interview/chatgpt | `c3bac5d8` |
| [plan/specification.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/specification.md) | debrief-interview/chatgpt | `792f1982` |
| [plan/specification.md](https://github.com/dhagan/505-coach/blob/1965b6b4e03a4383c6d4dcd79d2e3d68beba501e/plan/specification.md) | docs/debrief-requirements | `5afd6bf4` |
| [plan/specification.md](https://github.com/dhagan/505-coach/blob/8f6e44fb764f681ba2903d11af6b01625d73d516/plan/specification.md) | feature/t10a-leg-event-graph | `638a9271` |
| [plan/specification.md](https://github.com/dhagan/505-coach/blob/c8996de28ddf7ba28de282f815e97fa26117e54f/plan/specification.md) | feature/t36-ci-pages | `f7fcf17a` |
| [plan/tasks.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/tasks.md) | debrief-interview/chatgpt | `20efaec1` |
| [plan/tasks.md](https://github.com/dhagan/505-coach/blob/1965b6b4e03a4383c6d4dcd79d2e3d68beba501e/plan/tasks.md) | docs/debrief-requirements | `58081e94` |
| [plan/tasks.md](https://github.com/dhagan/505-coach/blob/5e2d9de22f80fd40f8eb19f411661b76e45fcd8f/plan/tasks.md) | feature/light-wind-legs | `82e635b9` |
| [plan/tasks.md](https://github.com/dhagan/505-coach/blob/8f6e44fb764f681ba2903d11af6b01625d73d516/plan/tasks.md) | feature/t10a-leg-event-graph | `1f6c293a` |
| [plan/tasks.md](https://github.com/dhagan/505-coach/blob/07e872e360bfd9f29b9fa81c68d099b984cf1581/plan/tasks.md) | feature/t21-tacks-headers | `cb9884bc` |
| [plan/tasks.md](https://github.com/dhagan/505-coach/blob/d0197d19790298ad7b506a47bd7144532921870f/plan/tasks.md) | feature/t24-time-split | `2616e672` |
| [plan/tasks.md](https://github.com/dhagan/505-coach/blob/c8996de28ddf7ba28de282f815e97fa26117e54f/plan/tasks.md) | feature/t36-ci-pages | `cded80d5` |
| [plan/tasks.md](https://github.com/dhagan/505-coach/blob/324f90fc1d50714ffb51a0847c0c0ba6c4e794b2/plan/tasks.md) | prototype/race1-validation | `c2bc1cfc` |
| [plan/traceability.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/traceability.md) | debrief-interview/chatgpt | `367524c5` |
| [plan/traceability.md](https://github.com/dhagan/505-coach/blob/8f6e44fb764f681ba2903d11af6b01625d73d516/plan/traceability.md) | feature/t10a-leg-event-graph | `934c6143` |
| [plan/validation/across-races.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/across-races.md) | debrief-interview/chatgpt | `3632c263` |
| [plan/validation/all-races.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/all-races.md) | debrief-interview/chatgpt | `e41d2e9b` |
| [plan/validation/all-races.md](https://github.com/dhagan/505-coach/blob/d0197d19790298ad7b506a47bd7144532921870f/plan/validation/all-races.md) | feature/t24-time-split | `31f4214a` |
| [plan/validation/all-races.md](https://github.com/dhagan/505-coach/blob/51386dd80df64879b28bb608226e7992dc0af3a0/plan/validation/all-races.md) | fix/mark-times | `e147d7c4` |
| [plan/validation/dashboard.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/dashboard.md) | debrief-interview/chatgpt | `81dc3e19` |
| [plan/validation/environment-source-inventory.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/environment-source-inventory.md) | debrief-interview/chatgpt | `dec54588` |
| [plan/validation/gate-regression.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/gate-regression.md) | debrief-interview/chatgpt | `6524ad6b` |
| [plan/validation/race1-9252.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-9252.md) | debrief-interview/chatgpt | `fb6fa41c` |
| [plan/validation/race1-courseside.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-courseside.md) | debrief-interview/chatgpt | `53a49601` |
| [plan/validation/race1-fleet.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-fleet.md) | debrief-interview/chatgpt | `eab71eac` |
| [plan/validation/race1-gatechoice.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-gatechoice.md) | debrief-interview/chatgpt | `471d2f41` |
| [plan/validation/race1-gybes.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-gybes.md) | debrief-interview/chatgpt | `1326289b` |
| [plan/validation/race1-heldspeed.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-heldspeed.md) | debrief-interview/chatgpt | `5f0dea65` |
| [plan/validation/race1-laylines.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-laylines.md) | debrief-interview/chatgpt | `72ec037a` |
| [plan/validation/race1-legs.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-legs.md) | debrief-interview/chatgpt | `2706bb3d` |
| [plan/validation/race1-legs.md](https://github.com/dhagan/505-coach/blob/8f6e44fb764f681ba2903d11af6b01625d73d516/plan/validation/race1-legs.md) | feature/t10a-leg-event-graph | `42489bb3` |
| [plan/validation/race1-maneuvers.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-maneuvers.md) | debrief-interview/chatgpt | `3f7d6214` |
| [plan/validation/race1-maneuvers.md](https://github.com/dhagan/505-coach/blob/8f6e44fb764f681ba2903d11af6b01625d73d516/plan/validation/race1-maneuvers.md) | feature/t10a-leg-event-graph | `b7345428` |
| [plan/validation/race1-maneuvers.md](https://github.com/dhagan/505-coach/blob/d0197d19790298ad7b506a47bd7144532921870f/plan/validation/race1-maneuvers.md) | feature/t24-time-split | `e67e778b` |
| [plan/validation/race1-places.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-places.md) | debrief-interview/chatgpt | `cbfb20b0` |
| [plan/validation/race1-roundings.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-roundings.md) | debrief-interview/chatgpt | `73af1316` |
| [plan/validation/race1-shifts.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-shifts.md) | debrief-interview/chatgpt | `be6882de` |
| [plan/validation/race1-shifts.md](https://github.com/dhagan/505-coach/blob/7c77897932f683a176f4462193399c613af80a3c/plan/validation/race1-shifts.md) | feature/t27-shifts | `72c3b34e` |
| [plan/validation/race1-start.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-start.md) | debrief-interview/chatgpt | `72da0894` |
| [plan/validation/race1-straightline.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-straightline.md) | debrief-interview/chatgpt | `628a3050` |
| [plan/validation/race1-tacks.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-tacks.md) | debrief-interview/chatgpt | `f289935c` |
| [plan/validation/race1-tacks.md](https://github.com/dhagan/505-coach/blob/07e872e360bfd9f29b9fa81c68d099b984cf1581/plan/validation/race1-tacks.md) | feature/t21-tacks-headers | `84610ac2` |
| [plan/validation/race1-timesplit.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-timesplit.md) | debrief-interview/chatgpt | `53d71f13` |
| [plan/validation/race1-topcone.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-topcone.md) | debrief-interview/chatgpt | `a410f7d3` |
| [plan/validation/race1-turncost.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-turncost.md) | debrief-interview/chatgpt | `9bf297be` |
| [plan/validation/race1-windcheck.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/race1-windcheck.md) | debrief-interview/chatgpt | `1445bf50` |
| [plan/validation/replay.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/replay.md) | debrief-interview/chatgpt | `45e7b6bb` |
| [plan/validation/results-ui.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/results-ui.md) | debrief-interview/chatgpt | `55c85184` |
| [plan/validation/storage-observation-benchmark.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/storage-observation-benchmark.md) | debrief-interview/chatgpt | `5343dc0f` |
| [plan/validation/tutorial.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/tutorial.md) | debrief-interview/chatgpt | `b83793c0` |
| [plan/validation/wind-source-search.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/validation/wind-source-search.md) | debrief-interview/chatgpt | `1abee466` |
| [plan/work-log.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/plan/work-log.md) | debrief-interview/chatgpt | `975e2924` |
| [plan/work-log.md](https://github.com/dhagan/505-coach/blob/1965b6b4e03a4383c6d4dcd79d2e3d68beba501e/plan/work-log.md) | docs/debrief-requirements | `f2109e30` |
| [plan/work-log.md](https://github.com/dhagan/505-coach/blob/f5f5fe45454b6b224292c7d9df2534a90247a9c2/plan/work-log.md) | docs/log-habits-merge | `56ad916f` |
| [plan/work-log.md](https://github.com/dhagan/505-coach/blob/1dc53d8c2c3227dfbfd356250903b7e103f79a52/plan/work-log.md) | feature/habits | `c8cf4808` |
| [plan/work-log.md](https://github.com/dhagan/505-coach/blob/5e2d9de22f80fd40f8eb19f411661b76e45fcd8f/plan/work-log.md) | feature/light-wind-legs | `f72b11b4` |
| [plan/work-log.md](https://github.com/dhagan/505-coach/blob/8f6e44fb764f681ba2903d11af6b01625d73d516/plan/work-log.md) | feature/t10a-leg-event-graph | `3ad7d103` |
| [plan/work-log.md](https://github.com/dhagan/505-coach/blob/07e872e360bfd9f29b9fa81c68d099b984cf1581/plan/work-log.md) | feature/t21-tacks-headers | `6c4297d7` |
| [plan/work-log.md](https://github.com/dhagan/505-coach/blob/d0197d19790298ad7b506a47bd7144532921870f/plan/work-log.md) | feature/t24-time-split | `6963b2d2` |
| [plan/work-log.md](https://github.com/dhagan/505-coach/blob/6f3a8e8abae61a0f49e5a3dd3a1bf05472545a5a/plan/work-log.md) | feature/t25-places | `27fc6e28` |
| [plan/work-log.md](https://github.com/dhagan/505-coach/blob/7c77897932f683a176f4462193399c613af80a3c/plan/work-log.md) | feature/t27-shifts | `937216d4` |
| [plan/work-log.md](https://github.com/dhagan/505-coach/blob/c8996de28ddf7ba28de282f815e97fa26117e54f/plan/work-log.md) | feature/t36-ci-pages | `756027e0` |
| [plan/work-log.md](https://github.com/dhagan/505-coach/blob/51386dd80df64879b28bb608226e7992dc0af3a0/plan/work-log.md) | fix/mark-times | `0f3f306f` |
| [plan/work-log.md](https://github.com/dhagan/505-coach/blob/324f90fc1d50714ffb51a0847c0c0ba6c4e794b2/plan/work-log.md) | prototype/race1-validation | `b4b367be` |
| [README.md](https://github.com/dhagan/505-coach/blob/678e6e73ad27d1936645c61c641b1fe765a265ea/README.md) | debrief-interview/chatgpt | `c922d31d` |
| [README.md](https://github.com/dhagan/505-coach/blob/8f6e44fb764f681ba2903d11af6b01625d73d516/README.md) | feature/t10a-leg-event-graph | `cdd3a831` |
| [README.md](https://github.com/dhagan/505-coach/blob/07e872e360bfd9f29b9fa81c68d099b984cf1581/README.md) | feature/t21-tacks-headers | `9097134a` |
| [README.md](https://github.com/dhagan/505-coach/blob/8c00dfd828832daf88018241e6944db5bf8257c0/README.md) | plan/architecture-review | `e5b91285` |
| [README.md](https://github.com/dhagan/505-coach/blob/324f90fc1d50714ffb51a0847c0c0ba6c4e794b2/README.md) | prototype/race1-validation | `d2f18694` |

### 5.2 All reachable unique commits (259)

UTC date; duplicate reachable commits listed once.

| UTC date | Commit | Subject |
|---|---|---|
| 2026-12-23 | [70fd74c4](https://github.com/dhagan/505-coach/commit/70fd74c44c15ef3dab71edcdd91c10f66d7d3d05) | Initialize private coaching project |
| 2026-12-23 | [e37b8065](https://github.com/dhagan/505-coach/commit/e37b8065bed23c0a639c5cd30acf8bf576dd9544) | Transfer planning handoff from Hayling project |
| 2026-12-23 | [128ab676](https://github.com/dhagan/505-coach/commit/128ab676ea5a5465c3a7720548884760a752f4cc) | Add architecture evaluation agenda |
| 2026-12-23 | [99e1936a](https://github.com/dhagan/505-coach/commit/99e1936aa144c5614a44852e4bd6fed14584698e) | Add public-safe dashboard placeholder |
| 2026-12-23 | [cf8421b7](https://github.com/dhagan/505-coach/commit/cf8421b75748cb2e54c7658fe78b6c1b7723552e) | Draft architecture alternatives and evaluation contracts |
| 2026-12-23 | [ce881348](https://github.com/dhagan/505-coach/commit/ce881348cf2c67c18df49f5cabbca8194e69a39e) | Add public-safe architecture review dashboard draft |
| 2026-12-23 | [4a3a30e2](https://github.com/dhagan/505-coach/commit/4a3a30e265fbf2f902cd682493f48da726537790) | Record initial competitor capability research and independent product requirements |
| 2026-12-23 | [b780e0a1](https://github.com/dhagan/505-coach/commit/b780e0a15bf81b21fec39ab4d5c3d68c9f0e4c54) | Record verified competitor findings and final analysis criteria |
| 2026-12-23 | [2e1af1e1](https://github.com/dhagan/505-coach/commit/2e1af1e1d6c753e8f76eb3cd3929964b5df84e2c) | Define executable prototype acceptance scenarios |
| 2026-12-23 | [a9c36b81](https://github.com/dhagan/505-coach/commit/a9c36b813d887ea033c927ccc9b18add39580356) | Add source-verified SAP, OutSail and SailSix competitor findings |
| 2026-12-23 | [4d13a9b2](https://github.com/dhagan/505-coach/commit/4d13a9b231c79b291432b236d725f263e5f908eb) | Integrate competitor findings into architecture specification and acceptance criteria |
| 2026-12-23 | [a2ff73f1](https://github.com/dhagan/505-coach/commit/a2ff73f1949b4f6bd82b535b7559cf18d86c278b) | Synchronize review dashboard with revision two product specification |
| 2026-12-23 | [9ccbf647](https://github.com/dhagan/505-coach/commit/9ccbf647098df87aa3f43c00d886e69da4c334c1) | Publish architecture decisions and competitive analysis in Pages documentation |
| 2026-12-23 | [8c00dfd8](https://github.com/dhagan/505-coach/commit/8c00dfd828832daf88018241e6944db5bf8257c0) | Link complete decision analysis from dashboard |
| 2026-12-23 | [3e434fa2](https://github.com/dhagan/505-coach/commit/3e434fa26b54fca387248a545e2d16ec37a04c43) | Implement first GPS normalization slice with provenance and gap detection |
| 2026-12-23 | [61a9b82c](https://github.com/dhagan/505-coach/commit/61a9b82c5b0a07548c7a7e33283b91ae7f06c69f) | Add reproducible GPS normalization regression tests |
| 2026-12-23 | [5a27d41d](https://github.com/dhagan/505-coach/commit/5a27d41d919364517fb0fbad485a1369287471cd) | Merge pull request #1 from dhagan/prototype/gps-ingestion |
| 2026-12-23 | [ef79cc93](https://github.com/dhagan/505-coach/commit/ef79cc93803b889476d4e4986ea357b8f11f8be8) | Establish agent operating instructions |
| 2026-12-23 | [a9316606](https://github.com/dhagan/505-coach/commit/a9316606e952bcef003a84012ca25212a0cd7fa2) | Refresh detailed engineering handoff and verified checkpoint |
| 2026-12-23 | [6b05370a](https://github.com/dhagan/505-coach/commit/6b05370ac6e6d6c3a25601a6154fadeed277f0fd) | Expand architecture review with decision register and validation gates |
| 2026-12-23 | [f009d926](https://github.com/dhagan/505-coach/commit/f009d926f256ff8467a5babc3454cbd7e951876d) | Expand handoff into standalone engineering and coaching continuity guide |
| 2026-12-23 | [bb0efe0c](https://github.com/dhagan/505-coach/commit/bb0efe0c98076af6b53611ad1b1d1f264f536460) | Establish chronological project work log |
| 2026-12-23 | [3bd6a42d](https://github.com/dhagan/505-coach/commit/3bd6a42dadc6f8fe08f0af04aa79f3ff2c255afe) | Require chronological work logging for future agents |
| 2026-12-23 | [3ab3faf3](https://github.com/dhagan/505-coach/commit/3ab3faf3d2649f01dc974a158a3217e478c97d7d) | Create canonical actionable engineering backlog |
| 2026-12-23 | [241fce3a](https://github.com/dhagan/505-coach/commit/241fce3a76c653c63e11ed01468f0f8da35da017) | Add concise normative product specification |
| 2026-12-23 | [102316b2](https://github.com/dhagan/505-coach/commit/102316b21ba4458430e9c504c85087ff88d91cde) | Make benchmark populations and comparison rules explicit |
| 2026-12-23 | [4b859dd8](https://github.com/dhagan/505-coach/commit/4b859dd81efcabbcb4df0eecaf44a5ba8670c33d) | Record specification, gap fix and parallel workstream decisions |
| 2026-12-24 | [dbfd3eb6](https://github.com/dhagan/505-coach/commit/dbfd3eb6b0265b540ca74edac10863bf061fe064) | Preserve KML prototype adjacency regression from 85ee7ca (coach/ingest.py) |
| 2026-12-24 | [7a6ecb09](https://github.com/dhagan/505-coach/commit/7a6ecb09e061f30547baa367206774635c1bce60) | Preserve KML prototype adjacency regression from 85ee7ca (tests/test_ingest.py) |
| 2026-12-24 | [73038eb8](https://github.com/dhagan/505-coach/commit/73038eb84728ef04274bcee1a43a4a3f26f2044d) | Carry KML adapter and fixtures from 85ee7ca (coach/kml.py) |
| 2026-12-24 | [983c1a73](https://github.com/dhagan/505-coach/commit/983c1a73d58da118ebacced821d96fbc25b84b61) | Carry KML adapter and fixtures from 85ee7ca (tests/test_kml.py) |
| 2026-12-24 | [9c5f4c2f](https://github.com/dhagan/505-coach/commit/9c5f4c2f7a59900066938570aece446704318623) | Add verified source-order and duplicate inspection diagnostics (coach/inspect_track.py) |
| 2026-12-24 | [524f572d](https://github.com/dhagan/505-coach/commit/524f572db9035692bccf4aacbf1f1d3abf92d6e4) | Add verified source-order and duplicate inspection diagnostics (tests/test_inspect_track.py) |
| 2026-12-24 | [6c85dc5b](https://github.com/dhagan/505-coach/commit/6c85dc5b8ec5d9431d9197441891a05edc93784c) | Run synthetic ingestion and inspection tests on GitHub Actions |
| 2026-12-24 | [076858ec](https://github.com/dhagan/505-coach/commit/076858ec4089664b194aeb65115600c94b9b6005) | Suppress motion adjacent to conflicting duplicate fixes |
| 2026-12-24 | [bc680c3e](https://github.com/dhagan/505-coach/commit/bc680c3e4a71171584d0aa374eea57c9eea3eb95) | Test ambiguous duplicate endpoints and stable lineage |
| 2026-12-24 | [398e05c4](https://github.com/dhagan/505-coach/commit/398e05c46f0f46e8307f52b0eaeb06d99499fc8d) | Record verified Race 1 source inspection and nine passing tests |
| 2026-12-24 | [83eabccd](https://github.com/dhagan/505-coach/commit/83eabccd0e53958cea036214463b410074ce3ac1) | Ignore private track files and local inspection artifacts |
| 2026-12-24 | [5d59d86f](https://github.com/dhagan/505-coach/commit/5d59d86f6a41f0822ced84e687bb1b8807a85684) | Record verified prototype status and evidence (plan/tasks.md) |
| 2026-12-24 | [c56d1bcb](https://github.com/dhagan/505-coach/commit/c56d1bcb92d989896f3374d00638e7066e1f391a) | Record verified prototype status and evidence (plan/handoff.md) |
| 2026-12-24 | [b26348d7](https://github.com/dhagan/505-coach/commit/b26348d794b3284880d1d100378751338e080f4d) | Record verified prototype status and evidence (plan/work-log.md) |
| 2026-12-24 | [61846368](https://github.com/dhagan/505-coach/commit/618463683e462eca37c2cd027a5cc013ee83325f) | Record verified prototype status and evidence (plan/specification.md) |
| 2026-12-24 | [771607fe](https://github.com/dhagan/505-coach/commit/771607fe4710ba37542502f25d0db46c9579a435) | Record verified prototype status and evidence (plan/competitive-evidence-2.md) |
| 2026-12-24 | [1c0daac6](https://github.com/dhagan/505-coach/commit/1c0daac62c0f704db65f2cd1553f5acc926126d6) | Record verified prototype status and evidence (docs/index.html) |
| 2026-12-24 | [c78abe9e](https://github.com/dhagan/505-coach/commit/c78abe9e6416163b8734e86cb3cf20fc7ccc58b9) | Record verified prototype status and evidence (README.md) |
| 2026-12-24 | [ee4e7116](https://github.com/dhagan/505-coach/commit/ee4e7116866c3f71c6a4abaf289db03ec9bfffa7) | Implement and test fleet reconciliation (coach/fleet_inventory.py) |
| 2026-12-24 | [cdb48ca8](https://github.com/dhagan/505-coach/commit/cdb48ca842e5343ede6347429ec1e0f5e43fd702) | Implement and test fleet reconciliation (coach/cohorts.py) |
| 2026-12-24 | [07b897eb](https://github.com/dhagan/505-coach/commit/07b897eb1ac71cf443fe4aea2f4fbe9eeac14b24) | Implement and test fleet reconciliation (tests/test_fleet_inventory.py) |
| 2026-12-24 | [d0a7b6d1](https://github.com/dhagan/505-coach/commit/d0a7b6d13aa428c712eef681eff63de0c0b3a1cc) | Implement and test fleet reconciliation (tests/test_cohorts.py) |
| 2026-12-24 | [30bd3700](https://github.com/dhagan/505-coach/commit/30bd3700659ead3aab6601deec2005d4d5d1c28b) | Record private T06 inventory/reference evidence (data/reference/hayling-2026-results.csv) |
| 2026-12-24 | [22023598](https://github.com/dhagan/505-coach/commit/22023598eb18cea0b7f340f6e09541dd3862f664) | Record private T06 inventory/reference evidence (data/reference/hayling-2026-race1-reviewed-aliases.csv) |
| 2026-12-24 | [1c373d11](https://github.com/dhagan/505-coach/commit/1c373d1182b04649b61a8a4cc26fc8fd33e9694c) | Record private T06 inventory/reference evidence (plan/validation/race1-fleet-inventory.csv) |
| 2026-12-24 | [d11df60c](https://github.com/dhagan/505-coach/commit/d11df60c3ba4a015edeb8189aaf850864a364539) | Record private T06 inventory/reference evidence (plan/validation/race1-cohort-candidate.csv) |
| 2026-12-24 | [c1079e6b](https://github.com/dhagan/505-coach/commit/c1079e6b78f4138f3ae64a9e0620a503ae3a2673) | Document full fleet source validation, published standings reconciliation and CI |
| 2026-12-24 | [37caf399](https://github.com/dhagan/505-coach/commit/37caf3990797acfcd5e8cdd992ee78e4dfe43e54) | Record verified T06 checkpoint and pending cohort decision (plan/tasks.md) |
| 2026-12-24 | [33231b18](https://github.com/dhagan/505-coach/commit/33231b18ea0b72adb199b498a8cb5c289fafe26f) | Record verified T06 checkpoint and pending cohort decision (plan/handoff.md) |
| 2026-12-24 | [4300dc4a](https://github.com/dhagan/505-coach/commit/4300dc4ae18d7dccf10d32311a00ee46f997366e) | Record verified T06 checkpoint and pending cohort decision (plan/work-log.md) |
| 2026-12-24 | [995ac919](https://github.com/dhagan/505-coach/commit/995ac919e9b66463ff24f7309e0ead33dd576bfe) | Record verified T06 checkpoint and pending cohort decision (plan/specification.md) |
| 2026-12-24 | [9cc60893](https://github.com/dhagan/505-coach/commit/9cc608939e0865ceadb783ca485430213247392a) | Record verified T06 checkpoint and pending cohort decision (docs/index.html) |
| 2026-12-24 | [3069b180](https://github.com/dhagan/505-coach/commit/3069b18065097d0970bf277a864d0431c6dccd46) | Record verified T06 checkpoint and pending cohort decision (README.md) |
| 2026-12-24 | [b8d5156d](https://github.com/dhagan/505-coach/commit/b8d5156d6bb1b4488f7163170e562ddc08691099) | Add reproducible observation storage experiment and parity evidence (coach/storage_benchmark.py) |
| 2026-12-24 | [91a1a976](https://github.com/dhagan/505-coach/commit/91a1a9765ea740a5376849ce2c78a21e1523263f) | Add reproducible observation storage experiment and parity evidence (tests/test_storage_benchmark.py) |
| 2026-12-24 | [662de4a1](https://github.com/dhagan/505-coach/commit/662de4a12987275335032328350b1f301fb910c6) | Add reproducible observation storage experiment and parity evidence (plan/validation/storage-observation-benchmark.json) |
| 2026-12-24 | [e17db1e9](https://github.com/dhagan/505-coach/commit/e17db1e93a95860d7bbfd5f5c42e7917283f3aed) | Add reproducible observation storage experiment and parity evidence (requirements-benchmark.txt) |
| 2026-12-24 | [54d02b6d](https://github.com/dhagan/505-coach/commit/54d02b6d289e12a8097b968397ef84836251b27b) | Exercise optional PyArrow parity in private GitHub Actions using synthetic fixtures |
| 2026-12-24 | [1e5bc4f8](https://github.com/dhagan/505-coach/commit/1e5bc4f82474770ec26f173b7158676fc621f693) | Document measured observation-storage parity, timings, corrected memory and limitations |
| 2026-12-24 | [a611ecce](https://github.com/dhagan/505-coach/commit/a611eccebc3ac4aa4f611d1df6f7f6789f188fff) | Document measured storage experiment and next replay checkpoint (plan/tasks.md) |
| 2026-12-24 | [4c235afe](https://github.com/dhagan/505-coach/commit/4c235afe7e26c73542a52110619afe43f99fe5d5) | Document measured storage experiment and next replay checkpoint (plan/handoff.md) |
| 2026-12-24 | [72b37ce2](https://github.com/dhagan/505-coach/commit/72b37ce2136e6d737a13c29dd75c9c0215ff3dc0) | Document measured storage experiment and next replay checkpoint (plan/work-log.md) |
| 2026-12-24 | [07f31174](https://github.com/dhagan/505-coach/commit/07f3117413385d41823afe01db338c3b8d095f58) | Document measured storage experiment and next replay checkpoint (plan/architecture-draft.md) |
| 2026-12-24 | [cad0629b](https://github.com/dhagan/505-coach/commit/cad0629b75eb2e91732dc9198ae886c747fa01e6) | Document measured storage experiment and next replay checkpoint (docs/index.html) |
| 2026-12-24 | [dee85df0](https://github.com/dhagan/505-coach/commit/dee85df0432fd4900adfdfec2bbd3103252217e6) | Document measured storage experiment and next replay checkpoint (README.md) |
| 2026-12-24 | [8fa0aafc](https://github.com/dhagan/505-coach/commit/8fa0aafca7f63ea3ae97c3c090f808c3066c2cd9) | T06: analysis-defaults.json configurable benchmark cohorts |
| 2026-12-24 | [4bc3aedd](https://github.com/dhagan/505-coach/commit/4bc3aeddd369792140a162352c52690acab566b1) | T06: config.py configurable benchmark cohorts |
| 2026-12-24 | [2990b05b](https://github.com/dhagan/505-coach/commit/2990b05b756d6c399cd7b625ddda3251aa34a272) | T06: cohorts.py configurable benchmark cohorts |
| 2026-12-24 | [bfbbedcb](https://github.com/dhagan/505-coach/commit/bfbbedcb141b8429301250d2678dacb34b3a0ae5) | T06: test_config.py configurable benchmark cohorts |
| 2026-12-24 | [d0113557](https://github.com/dhagan/505-coach/commit/d011355701f2f295e7b06f66fe21db78e087b988) | T06: test_cohorts.py configurable benchmark cohorts |
| 2026-12-24 | [50129bb4](https://github.com/dhagan/505-coach/commit/50129bb42b69387ad89fc090839242c1fe01fcb0) | T06: cohort-config-validation.json configurable benchmark cohorts |
| 2026-12-24 | [30c7b85f](https://github.com/dhagan/505-coach/commit/30c7b85ff88a7a85fb88d497556503d6c1394a71) | T06: document configurable cohort decision and validation |
| 2026-12-24 | [0c3f6f7f](https://github.com/dhagan/505-coach/commit/0c3f6f7fe612dcdf099fca56bf310ca29fb8753e) | T06: document configurable cohort decision and validation |
| 2026-12-24 | [1ee6e515](https://github.com/dhagan/505-coach/commit/1ee6e5151b636ab00c1d8d69311c0cba7ae1c822) | T06: document configurable cohort decision and validation |
| 2026-12-24 | [6bded167](https://github.com/dhagan/505-coach/commit/6bded1671b05088904f8a5da0089fb6d40f37617) | T06: document configurable cohort decision and validation |
| 2026-12-24 | [fe3dabc1](https://github.com/dhagan/505-coach/commit/fe3dabc11f05b4c7f5f27f859162cee9f28ad373) | T06: document configurable cohort decision and validation |
| 2026-12-24 | [68e8311c](https://github.com/dhagan/505-coach/commit/68e8311cfeecd4ffb0692a4c9e1cadd8632d6aa8) | T06: document configurable cohort decision and validation |
| 2026-12-24 | [fbc0eea9](https://github.com/dhagan/505-coach/commit/fbc0eea97fac453c6ccfebf3c5bb4aecf5e25fa5) | T08: add replay.py for private synchronized GPS replay |
| 2026-12-24 | [c9cd6bbc](https://github.com/dhagan/505-coach/commit/c9cd6bbce528a350bab0593cb22f7da43d72137e) | T08: add replay-model.js for private synchronized GPS replay |
| 2026-12-24 | [9ec0528d](https://github.com/dhagan/505-coach/commit/9ec0528dfdb6121905c2b39b6e8536e836051da7) | T08: add replay.html for private synchronized GPS replay |
| 2026-12-24 | [3edd9a1e](https://github.com/dhagan/505-coach/commit/3edd9a1e4faa1a46393d4723b6d084cab060b1bc) | T08: add replay-ui.js for private synchronized GPS replay |
| 2026-12-24 | [568e0395](https://github.com/dhagan/505-coach/commit/568e03959305e90a3456fe97f9c02f483bbc06ff) | T08: add test_replay.py for private synchronized GPS replay |
| 2026-12-24 | [06257fae](https://github.com/dhagan/505-coach/commit/06257fae5a5e50aaa1d971c1935c0224b7c5694b) | T08: add test_replay_model.js for private synchronized GPS replay |
| 2026-12-24 | [74f6dfdb](https://github.com/dhagan/505-coach/commit/74f6dfdb2e99e5fd537f1d3b423908e5504f7d72) | T08: add replay_browser_check.py for private synchronized GPS replay |
| 2026-12-24 | [3ca2ee2e](https://github.com/dhagan/505-coach/commit/3ca2ee2e6cd31e95d36997dff78423ea468d7ae5) | T08: add replay-validation.json for private synchronized GPS replay |
| 2026-12-24 | [1227f747](https://github.com/dhagan/505-coach/commit/1227f74702ce31a3896dbfd09623d68b8f244671) | T08: add replay-browser.yml for private synchronized GPS replay |
| 2026-12-24 | [82e235d8](https://github.com/dhagan/505-coach/commit/82e235d8efad3959b75bfee6a725c5c5a180661c) | T08: record replay semantics and validation evidence |
| 2026-12-24 | [2cc1e3d8](https://github.com/dhagan/505-coach/commit/2cc1e3d8fbbdfe6ccb14bef600ab49a2d0a9493e) | T08: checkpoint private replay and verification status |
| 2026-12-24 | [ac8d4fbc](https://github.com/dhagan/505-coach/commit/ac8d4fbcf16b268ef79c0b0e8f0c5ea7d7840205) | T08: checkpoint private replay and verification status |
| 2026-12-24 | [6c9820eb](https://github.com/dhagan/505-coach/commit/6c9820ebbe2e02bebb36335b78a50e2d6b99fc3e) | T08: checkpoint private replay and verification status |
| 2026-12-24 | [42c1e29e](https://github.com/dhagan/505-coach/commit/42c1e29e055df5a0b0d0ec326fe27a724cc5837a) | T08: checkpoint private replay and verification status |
| 2026-12-24 | [a205ccd8](https://github.com/dhagan/505-coach/commit/a205ccd8e4448f81dee9c7681627369366e06dec) | T08: checkpoint private replay and verification status |
| 2026-12-24 | [e6cef151](https://github.com/dhagan/505-coach/commit/e6cef15198593bc7132aa71e84d4938776d1916b) | T08: checkpoint private replay and verification status |
| 2026-12-24 | [d87086d5](https://github.com/dhagan/505-coach/commit/d87086d55283ed8a2bbaf874c5f319d780cd0b4e) | T08: verify regression and browser CI; close replay slice |
| 2026-12-24 | [0dadc57d](https://github.com/dhagan/505-coach/commit/0dadc57dc8344de954f7fb4fcbf0abfd04dde509) | T08: verify regression and browser CI; close replay slice |
| 2026-12-24 | [effa565a](https://github.com/dhagan/505-coach/commit/effa565ace57ea8948b79b08657321417752f181) | T08: verify regression and browser CI; close replay slice |
| 2026-12-24 | [4ca6ef3d](https://github.com/dhagan/505-coach/commit/4ca6ef3dc48164fa0985503b435f1a7bb8ef9dfe) | T08: verify regression and browser CI; close replay slice |
| 2026-12-24 | [8b3ea8c9](https://github.com/dhagan/505-coach/commit/8b3ea8c94407c595e5d9760ebbf7dffbd88322b0) | T08: verify regression and browser CI; close replay slice |
| 2026-12-24 | [8229a767](https://github.com/dhagan/505-coach/commit/8229a7672e64d20a94c3145eb5d372ab319e3b36) | T08: verify regression and browser CI; close replay slice |
| 2026-12-24 | [bdc2e84a](https://github.com/dhagan/505-coach/commit/bdc2e84a52eb1b6a9d500f00b2b7dfb281f2a310) | T09: add gate-defaults.json for configurable guard-track gate reconstruction |
| 2026-12-24 | [1fc66f77](https://github.com/dhagan/505-coach/commit/1fc66f773aad7d059e090f0b87af4a152f43a498) | T09: add course_context.py for configurable guard-track gate reconstruction |
| 2026-12-24 | [b9222be2](https://github.com/dhagan/505-coach/commit/b9222be2299d9a5d88e7544ac30dc8016f07dea8) | T09: add gate.py for configurable guard-track gate reconstruction |
| 2026-12-24 | [90e54f61](https://github.com/dhagan/505-coach/commit/90e54f612f411314188cacdcafc093cb7d4d83ab) | T09: add test_gate.py for configurable guard-track gate reconstruction |
| 2026-12-24 | [6d333a75](https://github.com/dhagan/505-coach/commit/6d333a75c6529c4bcb7ef6e196b528d53dd17ade) | T09: add race1-gate-validation.json for configurable guard-track gate reconstruction |
| 2026-12-24 | [a648687f](https://github.com/dhagan/505-coach/commit/a648687f09663b2ef8567e7088be3cbfb4d8fc26) | T09: observed limit passage and ten-race regression (gate-defaults.json) |
| 2026-12-24 | [be22c47c](https://github.com/dhagan/505-coach/commit/be22c47c544df0f50dc58ff0cda414d7c56b46e9) | T09: observed limit passage and ten-race regression (course_context.py) |
| 2026-12-24 | [977f1221](https://github.com/dhagan/505-coach/commit/977f122105cddc7276e9edab0fbb42d4aca58c9d) | T09: observed limit passage and ten-race regression (gate.py) |
| 2026-12-24 | [77202680](https://github.com/dhagan/505-coach/commit/7720268001dc300b0e65a406f1b77f43446d8bdd) | T09: observed limit passage and ten-race regression (gate_regression.py) |
| 2026-12-24 | [0b07d533](https://github.com/dhagan/505-coach/commit/0b07d5339a283fc0389dcd2c8eccd252b352b337) | T09: observed limit passage and ten-race regression (test_gate.py) |
| 2026-12-24 | [98c2504e](https://github.com/dhagan/505-coach/commit/98c2504e876ccf49b4897467b9a06704308b720b) | T09: observed limit passage and ten-race regression (race1-gate-validation.json) |
| 2026-12-24 | [72c1c6cb](https://github.com/dhagan/505-coach/commit/72c1c6cbcbea6ee64b286d4f8d6f50c8b8383a9f) | T09: observed limit passage and ten-race regression (gate-ten-race-regression.json) |
| 2026-12-24 | [b7615495](https://github.com/dhagan/505-coach/commit/b76154955248be5bb88eb04e20d68bcb8453ef6c) | T09: document ten-race guard/limit regression and Race 1 crossings |
| 2026-12-24 | [8d105a1a](https://github.com/dhagan/505-coach/commit/8d105a1acb37c0a6445d6b4de86bc5132dd4e5d2) | T09: document observed gate opening and actual ten-race regression |
| 2026-12-24 | [36130bed](https://github.com/dhagan/505-coach/commit/36130bed4f7707c252985ea068bfa1b49f62d02a) | T09: document observed gate opening and actual ten-race regression |
| 2026-12-24 | [a459ddfa](https://github.com/dhagan/505-coach/commit/a459ddfaa1972f930463e06a19a086c5ec5a0932) | T09: document observed gate opening and actual ten-race regression |
| 2026-12-24 | [6e28fe02](https://github.com/dhagan/505-coach/commit/6e28fe02a10c71334fc8294b5eaed85b757ffdf7) | T09: document observed gate opening and actual ten-race regression |
| 2026-12-24 | [b809e98f](https://github.com/dhagan/505-coach/commit/b809e98f27b78592e27c3e6947f95abdc1843372) | T09: document observed gate opening and actual ten-race regression |
| 2026-12-24 | [24c71aa4](https://github.com/dhagan/505-coach/commit/24c71aa4a3c8b4805037ef6f2cf96c6fa5628a51) | T09: document observed gate opening and actual ten-race regression |
| 2026-12-24 | [7529bfe4](https://github.com/dhagan/505-coach/commit/7529bfe43fa537c4f2ee758db36a87f3739bd60a) | T09: record verified 42-test GitHub Actions checkpoint |
| 2026-12-24 | [c68d538b](https://github.com/dhagan/505-coach/commit/c68d538b31f5b3bfb394cd0071399da34375922c) | T09: record verified 42-test GitHub Actions checkpoint |
| 2026-12-24 | [9653eb60](https://github.com/dhagan/505-coach/commit/9653eb60f48a9e352ad6965b34160e977802c6e4) | T09: record verified 42-test GitHub Actions checkpoint |
| 2026-12-24 | [81adaaf7](https://github.com/dhagan/505-coach/commit/81adaaf788a5b4ea23661c27c3af049b0e876a20) | T09: record verified 42-test GitHub Actions checkpoint |
| 2026-12-24 | [b8403249](https://github.com/dhagan/505-coach/commit/b8403249df98c4562eb3d046795d120cf2ca7fce) | Record original design and UI acceptance audit |
| 2026-12-24 | [201b1d0c](https://github.com/dhagan/505-coach/commit/201b1d0cd6997ed819d2c4217af2eb6391729da5) | Extend canonical backlog for environmental inputs and UI acceptance |
| 2026-12-24 | [c19f5be4](https://github.com/dhagan/505-coach/commit/c19f5be4881ac85b6f64fa3bbe2ec57396406248) | Log task management and environment scope update |
| 2026-12-24 | [a789290f](https://github.com/dhagan/505-coach/commit/a789290fff3b8344e1f9e8db0df1ba8c2fabb3ca) | Refresh handoff with audited backlog and next steps |
| 2026-12-24 | [cd67cf27](https://github.com/dhagan/505-coach/commit/cd67cf27540f3e006eb8c7aefd8f7342cd6149fd) | Record verified weather inventory and unresolved current file |
| 2026-12-24 | [41fbb2bb](https://github.com/dhagan/505-coach/commit/41fbb2bb172791e93c4dd2340dc04a99aa268b4e) | Mark environmental source inventory partial |
| 2026-12-24 | [d7a5fc79](https://github.com/dhagan/505-coach/commit/d7a5fc79b67e92bd56705c476b430f5a0076190f) | Log verified source inventory and missing current file |
| 2026-12-24 | [c4c97ba1](https://github.com/dhagan/505-coach/commit/c4c97ba1ce963f82faa5816b361eef09fb622c85) | T11b: normalize original wind and current observations |
| 2026-12-24 | [972cc94f](https://github.com/dhagan/505-coach/commit/972cc94f5d46c834b11fd5afb421a8826f53ef8f) | T11b: add reproducible private source batch |
| 2026-12-24 | [40ec41e1](https://github.com/dhagan/505-coach/commit/40ec41e11cccc2f8b8bf0496eef55ddec9812d2b) | T11b: pin recovered environmental source manifest |
| 2026-12-24 | [6f60d5d3](https://github.com/dhagan/505-coach/commit/6f60d5d34d596ce56a748952685efe223af95c43) | T11b: test source integrity, UTC and vector conventions |
| 2026-12-24 | [e636d31d](https://github.com/dhagan/505-coach/commit/e636d31ddae6550c113ee4d4cbd139ebb2b6d780) | T11: record recovered current source and normalization validation |
| 2026-12-24 | [e5785a08](https://github.com/dhagan/505-coach/commit/e5785a088666c7dffea70e85bbe824a9ebcbde7b) | Record T11 milestones and stable backlog policy |
| 2026-12-24 | [d6b8c189](https://github.com/dhagan/505-coach/commit/d6b8c189912968d05b0c3889fa8753c53c63bdf2) | Handoff: recovered environment source milestone |
| 2026-12-24 | [324f90fc](https://github.com/dhagan/505-coach/commit/324f90fc1d50714ffb51a0847c0c0ba6c4e794b2) | Log T11 source recovery, adapter validation and backlog policy |
| 2026-12-24 | [cd021de8](https://github.com/dhagan/505-coach/commit/cd021de8da774845c591bd3986e06c9adc869749) | T10a: add leg boundaries and source-linked event graph |
| 2026-12-24 | [9ad14b30](https://github.com/dhagan/505-coach/commit/9ad14b308d80851340725318f35f769ef5319af1) | Record owner acceptance of T10a |
| 2026-12-24 | [6150b8d4](https://github.com/dhagan/505-coach/commit/6150b8d44a791e0f0eb86eec03aadd43842c7932) | T01a: add requirements traceability matrix |
| 2026-12-24 | [7538b860](https://github.com/dhagan/505-coach/commit/7538b860851d96d5c2d93a25d90041d0ec3a707a) | T16a: add stage runner with provenance manifests and developer dashboard |
| 2026-12-24 | [494e58e9](https://github.com/dhagan/505-coach/commit/494e58e9ea646dc10ef5782391e901b53b15e3d4) | T16a: clarify dashboard wording and document how to run it |
| 2026-12-24 | [a4da7511](https://github.com/dhagan/505-coach/commit/a4da751178e0c0e40a4ef3ff3fb36e06eb7228a5) | T20a: add sailor results page scaffold with one shared selection |
| 2026-12-24 | [cdcd7465](https://github.com/dhagan/505-coach/commit/cdcd7465963cc6dd6c896ac8d8af0ae30c7b8fa9) | T16a: record exact dashboard validation steps |
| 2026-12-24 | [fd7c3f33](https://github.com/dhagan/505-coach/commit/fd7c3f33a8644aedad00ac8aa0cbcac8396eed5c) | T10b: add candidate maneuver and rounding phases |
| 2026-12-24 | [60c7a310](https://github.com/dhagan/505-coach/commit/60c7a310d54a3422687a1ea51f0a76bb60083595) | Add a local viewer for pages and evidence |
| 2026-12-24 | [fe49282a](https://github.com/dhagan/505-coach/commit/fe49282a85c3e4671ca9c8aa5de4407866bfab62) | Merge t01a-traceability-436de0 |
| 2026-12-24 | [f8c8c1f1](https://github.com/dhagan/505-coach/commit/f8c8c1f135bb160f6521a69eb0e66f77c0b2f205) | Merge t20a-results-ui-3e65c9 |
| 2026-12-24 | [e82a2fea](https://github.com/dhagan/505-coach/commit/e82a2feaa776d8a348124ac1ca401057f98cbbf2) | Merge t16a-dev-dashboard-4fc2dc |
| 2026-12-24 | [300e4770](https://github.com/dhagan/505-coach/commit/300e47702a795895c3173eed27491ff0574eec44) | Merge t10b-maneuver-phases-22bed6 |
| 2026-12-24 | [dc7b1a39](https://github.com/dhagan/505-coach/commit/dc7b1a392ecede242969dd7731d2657fc6ec7d1e) | Add missing sailing analysis tasks and maneuver dashboard stage |
| 2026-12-24 | [8f6e44fb](https://github.com/dhagan/505-coach/commit/8f6e44fb764f681ba2903d11af6b01625d73d516) | Define overstanding and add top-of-the-cone analysis |
| 2026-12-24 | [c57e18dd](https://github.com/dhagan/505-coach/commit/c57e18dda826a1437c4cdcf202d597488e55fc08) | T35: specify the sailing analysis measures as R11 |
| 2026-12-24 | [c8996de2](https://github.com/dhagan/505-coach/commit/c8996de28ddf7ba28de282f815e97fa26117e54f) | T36: build and check pages on GitHub from made-up data |
| 2026-12-24 | [8456f2df](https://github.com/dhagan/505-coach/commit/8456f2dfb1314600ac63d42b602ccdda169f9f8e) | Mark T36 done after GitHub checks passed |
| 2026-12-24 | [07e872e3](https://github.com/dhagan/505-coach/commit/07e872e360bfd9f29b9fa81c68d099b984cf1581) | T21, T27: port and starboard time, headers and wind arrows |
| 2026-12-24 | [29b7daea](https://github.com/dhagan/505-coach/commit/29b7daea2527c772b88e7b4b123892ed52886a13) | T10b: add private page for manual maneuver review |
| 2026-12-24 | [918eaacb](https://github.com/dhagan/505-coach/commit/918eaacbdbb6aeffd18a9bce8bc0a6df8cf06fb2) | T10b review: put estimated upwind at the top of the map |
| 2026-12-24 | [bcc64faa](https://github.com/dhagan/505-coach/commit/bcc64faa02423d14cf718b9c88b63ac39f50dce8) | Merge main into T10b review branch |
| 2026-12-24 | [59773821](https://github.com/dhagan/505-coach/commit/5977382144130954e2cc3d21466c45c3fe8743bb) | Add maneuver review to the home page |
| 2026-12-24 | [7897e53d](https://github.com/dhagan/505-coach/commit/7897e53dfde2ba6c289c4cdb185b45ddfd7c8a62) | Maneuver review: show angles off the estimated wind |
| 2026-12-24 | [817c9566](https://github.com/dhagan/505-coach/commit/817c95661258071abf859f4f92076de0b43156e5) | T22: straight-line speed, angle and progress on each tack |
| 2026-12-24 | [1e2494d5](https://github.com/dhagan/505-coach/commit/1e2494d51b05a44207df3fcc44c35bce50fc85b3) | Add 25 coaching questions as the results front page, with a matching page plan |
| 2026-12-24 | [40448ff8](https://github.com/dhagan/505-coach/commit/40448ff844c9c3db0a6b51c47c5d1e3551fae305) | T28: laylines and overstanding on the beats |
| 2026-12-24 | [02c7a756](https://github.com/dhagan/505-coach/commit/02c7a756356bb65d31debcd6558a948833ef9712) | T34, T23: top of the beat, and what each tack and gybe cost |
| 2026-12-24 | [452ff4cd](https://github.com/dhagan/505-coach/commit/452ff4cdac0c912f841b16cd18808aa1ff4d679a) | Log the merged coaching questions and T22, T23, T28, T34 results |
| 2026-12-24 | [50ac69ed](https://github.com/dhagan/505-coach/commit/50ac69edc0c24fc12e51f81c595485ebc660c44d) | T26, T29: the gate start, and side of the beat |
| 2026-12-24 | [3cdbb56c](https://github.com/dhagan/505-coach/commit/3cdbb56ced9ab9ddfeff502caf29060e57f3c52d) | T27: how boats answered the wind shifts (not yet on the results page) |
| 2026-12-24 | [6f3a8e8a](https://github.com/dhagan/505-coach/commit/6f3a8e8abae61a0f49e5a3dd3a1bf05472545a5a) | T25: places gained and lost, and where on each leg |
| 2026-12-24 | [7b3334ba](https://github.com/dhagan/505-coach/commit/7b3334ba174b782cd4f4baf9ed361e94242f474a) | T27: note what happened early on leg 4 |
| 2026-12-25 | [1da0b465](https://github.com/dhagan/505-coach/commit/1da0b465667e07b917f860020625c2b906e9af6f) | Merge T25 places with T27 wind shifts |
| 2026-12-25 | [7c778979](https://github.com/dhagan/505-coach/commit/7c77897932f683a176f4462193399c613af80a3c) | T27: put the wind shift answer on the results page |
| 2026-12-25 | [e89ee775](https://github.com/dhagan/505-coach/commit/e89ee7753a257bf4bc652bd6d660ee42b90baef5) | T24: split lost time into distance, speed and turns; check wind stations |
| 2026-12-25 | [c521ccb8](https://github.com/dhagan/505-coach/commit/c521ccb878e3e22ff9b7389aaafb8640e3d1f9b7) | T16b: runnable tutorial on a made-up race |
| 2026-12-25 | [39544577](https://github.com/dhagan/505-coach/commit/39544577b699c140365b130aeeac941ab796fb52) | T31 and question 24: held speed through a leg, and mark roundings (not yet connected) |
| 2026-12-25 | [80027a07](https://github.com/dhagan/505-coach/commit/80027a07b579f45f1d490b962598737c779a1cf6) | Downwind choices: gybes and side of the run, and which gate mark |
| 2026-12-25 | [e491c3f3](https://github.com/dhagan/505-coach/commit/e491c3f36a95d686041d1893acd02b0a3dd5f553) | T15a: build any race with one command, not only Race 1 |
| 2026-12-25 | [46655e5c](https://github.com/dhagan/505-coach/commit/46655e5c1c2c5ff817009269e215217291332519) | T15a: evidence for all ten races, and a warning for wrong mark times |
| 2026-12-25 | [99640df3](https://github.com/dhagan/505-coach/commit/99640df3994ebd3d5255d61a2871964f6e20ef62) | Merge downwind choices |
| 2026-12-25 | [d685ebd3](https://github.com/dhagan/505-coach/commit/d685ebd3fcee69c458ab214200e5057c5e70bdaf) | Merge T31 held speed and mark roundings |
| 2026-12-25 | [275ec7cd](https://github.com/dhagan/505-coach/commit/275ec7cd45a6b66d61809153bece2ed28bad2e48) | Merge T16b tutorial |
| 2026-12-25 | [b1f47ac1](https://github.com/dhagan/505-coach/commit/b1f47ac1ee60f9827e038ac5734fb453e13dd0e4) | Merge T15a: any race with one command |
| 2026-12-25 | [d0197d19](https://github.com/dhagan/505-coach/commit/d0197d19790298ad7b506a47bd7144532921870f) | Put speed, rounding and downwind answers and the tutorial on the pages |
| 2026-12-25 | [07458198](https://github.com/dhagan/505-coach/commit/0745819836696d6ca260f35a56887b3e0a51f246) | Choose the right pass of each mark |
| 2026-12-25 | [cb35ca70](https://github.com/dhagan/505-coach/commit/cb35ca708aff6b5f8f7fa120e6324b76231999f1) | Record the rebuilt races and correct USA 9252's Race 3 place |
| 2026-12-25 | [51386dd8](https://github.com/dhagan/505-coach/commit/51386dd80df64879b28bb608226e7992dc0af3a0) | Correct USA 9252's Race 2 place in the evidence |
| 2026-12-25 | [5e2d9de2](https://github.com/dhagan/505-coach/commit/5e2d9de22f80fd40f8eb19f411661b76e45fcd8f) | Tell upwind from downwind when speeds are similar |
| 2026-12-25 | [1dc53d8c](https://github.com/dhagan/505-coach/commit/1dc53d8c2c3227dfbfd356250903b7e103f79a52) | Compare races and answer what repeats |
| 2026-12-25 | [f5f5fe45](https://github.com/dhagan/505-coach/commit/f5f5fe45454b6b224292c7d9df2534a90247a9c2) | Record the merge of the race comparison and light-wind work |
| 2026-12-25 | [2a1c5520](https://github.com/dhagan/505-coach/commit/2a1c5520a4647b1e9dada20c4b387e1f0427a62a) | Start the debrief requirements |
| 2026-12-25 | [cbdb3f84](https://github.com/dhagan/505-coach/commit/cbdb3f843688c0179c80d2d9553170c4c628592b) | Put the owner's tenet first in the debrief requirements |
| 2026-12-25 | [1965b6b4](https://github.com/dhagan/505-coach/commit/1965b6b4e03a4383c6d4dcd79d2e3d68beba501e) | Add debrief buckets and the best track on the course |
| 2026-12-25 | [ea4c16ab](https://github.com/dhagan/505-coach/commit/ea4c16ab5de183fa03d4f0a42b87939998183368) | Move the debrief interview to its own branch |
| 2026-12-25 | [17fcfd33](https://github.com/dhagan/505-coach/commit/17fcfd331e6b308bcbda25407c1f53692445ae25) | Search for other wind sources (T37) |
| 2026-12-25 | [9746d1b7](https://github.com/dhagan/505-coach/commit/9746d1b713fdf1e9cd48f4dc3278a6133874212d) | Set bucket one of the debrief interview |
| 2026-12-25 | [18a47ae2](https://github.com/dhagan/505-coach/commit/18a47ae2db1dee1afbb2220d81d223568b105678) | Set bucket two of the debrief interview |
| 2026-12-25 | [eee34b91](https://github.com/dhagan/505-coach/commit/eee34b91aa2accb724855d9f6e5d51c5d68fb31b) | Add the gate question to bucket two |
| 2026-12-25 | [0fea1922](https://github.com/dhagan/505-coach/commit/0fea1922065ba4a2423c1932b1fac1efbbf44a59) | Set bucket three of the debrief interview |
| 2026-12-25 | [c9a14871](https://github.com/dhagan/505-coach/commit/c9a14871faa05f0607cf3d06af0ee3fcd3195950) | Move the mistakes to bucket four |
| 2026-12-25 | [9e767bfb](https://github.com/dhagan/505-coach/commit/9e767bfbafec8cad1fc0ab5008ccc5a6d2ccd1e4) | Set bucket four and open the requirements with the five buckets |
| 2026-12-25 | [fea8449f](https://github.com/dhagan/505-coach/commit/fea8449f911dc83292a95fa74203521a750e37d4) | Take the bookkeeping notes out of the five buckets |
| 2026-12-25 | [181d97ad](https://github.com/dhagan/505-coach/commit/181d97adabe7a1c08b0c8d8ce8bdc4b779952fc5) | Call the debrief sections parts |
| 2026-12-25 | [b18c2d8b](https://github.com/dhagan/505-coach/commit/b18c2d8b1be7d891a2614451ae7c0c1c936f8013) | Reword the debrief tenet |
| 2026-12-25 | [745ffb22](https://github.com/dhagan/505-coach/commit/745ffb22b15fa5efdb12c485c4b9adec00ffdcff) | Say the debrief is derived by code |
| 2026-12-25 | [2f92596c](https://github.com/dhagan/505-coach/commit/2f92596c7778ccd9f223814320c50d3998e490ac) | Show each answer, then how it was determined |
| 2026-12-25 | [813d247a](https://github.com/dhagan/505-coach/commit/813d247ad7d286d0d0b751feb147497d754225fb) | Show how sure each answer is |
| 2026-12-25 | [e33cbb2a](https://github.com/dhagan/505-coach/commit/e33cbb2a2beea9915cafb4161607dfa13352440c) | Show the answers as a table |
| 2026-12-25 | [04b47120](https://github.com/dhagan/505-coach/commit/04b4712097e4fc066dc1ee53840e5823c6960fdf) | Keep the answer table to one line |
| 2026-12-25 | [e3c0b3d6](https://github.com/dhagan/505-coach/commit/e3c0b3d63c9bb867940161b721d54a1f2a5717ad) | Show a percentage in the example table |
| 2026-12-25 | [41009e25](https://github.com/dhagan/505-coach/commit/41009e2590d92ee45179b7cd74a34d1c511bdfa8) | Move the derived by code line to How we show it |
| 2026-12-25 | [9c5ca942](https://github.com/dhagan/505-coach/commit/9c5ca94202675a12202f42150894e66d8fdf33c1) | Reword the track analysis line |
| 2026-12-25 | [68c51dec](https://github.com/dhagan/505-coach/commit/68c51dec46be967885edba11d947feca364a6ebd) | Rename the section to How it works |
| 2026-12-25 | [b46ccada](https://github.com/dhagan/505-coach/commit/b46ccada0dd007a34d2a7f578634f44f4dca559e) | Label the debrief sections S1 to S5 |
| 2026-12-25 | [83874368](https://github.com/dhagan/505-coach/commit/8387436874196c70796cd130222bf600acbb18f6) | Drop the bullets from the section list |
| 2026-12-25 | [ffa0aa3e](https://github.com/dhagan/505-coach/commit/ffa0aa3e7ac6faeda0bf8aa6967f464def81f4bc) | Add maneuvers to S1 |
| 2026-12-25 | [d1d55522](https://github.com/dhagan/505-coach/commit/d1d5552255756eb3dd4fd39e80ebee52f9082286) | Shorten the S1 lines |
| 2026-12-25 | [625c41af](https://github.com/dhagan/505-coach/commit/625c41afd2b0fb11b892183ff87786553409caae) | Letter the debrief sections R, L, C, M and H |
| 2026-12-25 | [6d91a66b](https://github.com/dhagan/505-coach/commit/6d91a66b3d8dd4c99e76f30bb0425b7bf74d3ca7) | Shorten the headings under mistakes |
| 2026-12-25 | [d53abb5c](https://github.com/dhagan/505-coach/commit/d53abb5cf2304304e682e269a119f853fd858887) | Keep S1 to S5 on the sections, with the letters |
| 2026-12-25 | [49c2c6ba](https://github.com/dhagan/505-coach/commit/49c2c6baa118a688e71d7c21196cf2e6c07814f4) | Put each section letter at the end with its meaning |
| 2026-12-25 | [89d67ff0](https://github.com/dhagan/505-coach/commit/89d67ff017e38dd61ff3990562d99f7734e1568f) | Name each section after its letter |
| 2026-12-25 | [3e46bc83](https://github.com/dhagan/505-coach/commit/3e46bc839e72a948cfebfbad42919c8851174588) | Drop the overlapping leaders question |
| 2026-12-25 | [854d20c9](https://github.com/dhagan/505-coach/commit/854d20c9fe3762b4badd2db33bf017968e3f5a91) | Call S4 Errors |
| 2026-12-25 | [646be940](https://github.com/dhagan/505-coach/commit/646be9407c4297a603add3ee620a43e031851f6b) | Say errors, not mistakes, in the debrief questions |
| 2026-12-25 | [4d9ef888](https://github.com/dhagan/505-coach/commit/4d9ef888a95b33553cf0d18ea4e9183c56b0c5ff) | Go back to mistakes in the debrief questions |
| 2026-12-25 | [286afe62](https://github.com/dhagan/505-coach/commit/286afe62d55c2603eeb25a503e85cf6404077495) | Write the debrief specification and tasks |
| 2026-12-25 | [8db38205](https://github.com/dhagan/505-coach/commit/8db3820530047899b51d0518c974450d5ce44334) | Number the specification rules from 1 |
| 2026-12-25 | [7d9279ee](https://github.com/dhagan/505-coach/commit/7d9279eea615ae67846d2dc6b3baafc45325b96b) | Trim the specification rules to one line each |
| 2026-12-25 | [8940fe6b](https://github.com/dhagan/505-coach/commit/8940fe6b8cded981de850586c28bb8db24686a89) | Group the specification and move product rules out of AGENTS.md |
| 2026-12-25 | [36d38444](https://github.com/dhagan/505-coach/commit/36d38444b7e8ab25d37ead093ad6a3a46ad97211) | Move the remaining rules out of Decisions |
| 2026-12-25 | [d921a6f4](https://github.com/dhagan/505-coach/commit/d921a6f47ab7d4a16540e8365e44eedfaea3288f) | Take the Rules heading off the specification |
| 2026-12-25 | [0359b42c](https://github.com/dhagan/505-coach/commit/0359b42cca95a3a67f4265b17a512aceac998503) | Put the JSON event graph in the main list |
| 2026-12-25 | [093117f5](https://github.com/dhagan/505-coach/commit/093117f5f6fd262d36088a20170130d04f8ac81c) | Merge overlapping lines in the specification |
| 2026-12-25 | [597f9682](https://github.com/dhagan/505-coach/commit/597f9682c341449d45faa12d00593b8a5f2cee13) | Say the debrief words come from templates |
| 2026-12-25 | [20313950](https://github.com/dhagan/505-coach/commit/20313950ec777ace7515ffe64fe0a523bdf352b8) | Point to the summary table in the requirements |
| 2026-12-25 | [6fef9957](https://github.com/dhagan/505-coach/commit/6fef9957be1c25742acff84437413350c255d11c) | Name the summary table headings |
| 2026-12-25 | [2435bc40](https://github.com/dhagan/505-coach/commit/2435bc406485d200f29aed12bf4a7fb70f45c81b) | Put can't call it under How sure |
| 2026-12-25 | [e3788328](https://github.com/dhagan/505-coach/commit/e3788328835ad40a6e4b96868cdee1dc6b863297) | Say not enough data instead of can't call it |
| 2026-12-25 | [5697817f](https://github.com/dhagan/505-coach/commit/5697817f1f2a0caa818f328bccf3b8a543ef8e2e) | Use four levels for how sure an answer is |
| 2026-12-25 | [1935c832](https://github.com/dhagan/505-coach/commit/1935c83249faaa76e27b65382e041b3e169d007b) | Trim line 4 to boat park wording |
| 2026-12-25 | [79779eeb](https://github.com/dhagan/505-coach/commit/79779eeb5ffe9a4ba40501930de984511d8287eb) | Mark opening an answer on the track as a maybe |
| 2026-12-25 | [30c19e61](https://github.com/dhagan/505-coach/commit/30c19e614ac54d844c52dd41dc223246130f6b74) | Suggest hotspots on the track |
| 2026-12-25 | [7bb47f35](https://github.com/dhagan/505-coach/commit/7bb47f3535bf8499f4aaf304a76ddc58e34e7a4c) | Remove the good, OK and bad line |
| 2026-12-25 | [5050da2f](https://github.com/dhagan/505-coach/commit/5050da2f5dbb216670a30017ca3ecf461fe0c834) | Agree who we compare with and who the leaders are |
| 2026-12-25 | [965da795](https://github.com/dhagan/505-coach/commit/965da795a7de26f6d759588d9677c8f39f8ad701) | Correct who the leaders are |
| 2026-12-25 | [1867e23f](https://github.com/dhagan/505-coach/commit/1867e23fadbcab9647662864e8d4693f509750a4) | Leave out inverted races |
| 2026-12-25 | [72d6a9ff](https://github.com/dhagan/505-coach/commit/72d6a9ff092efcea27a3e0b3906811aa8eeb3439) | Remove the mistake test |
| 2026-12-25 | [cb527e08](https://github.com/dhagan/505-coach/commit/cb527e08e97887a950d446b4dbd0cf439102facf) | Give inverted races a debrief but keep them out of the final mistakes |
| 2026-12-25 | [2780f386](https://github.com/dhagan/505-coach/commit/2780f3861ffda2fc59bc47dacb8563c58933bc5a) | State gains and losses in boat lengths |
| 2026-12-25 | [2f1858e2](https://github.com/dhagan/505-coach/commit/2f1858e21e24c76215e2ebc285436ff3762b6c93) | Say these are gate starts |
| 2026-12-25 | [c95d7357](https://github.com/dhagan/505-coach/commit/c95d7357d956f32a5c8b49dda5fccc55b9718f7c) | Start a fresh 505 Coach debrief requirements interview |
| 2026-12-25 | [678e6e73](https://github.com/dhagan/505-coach/commit/678e6e73ad27d1936645c61c641b1fe765a265ea) | Preserve the five original sections as the interview starting point |

## 6. Historical upstream research appendix

The following is the prior 505-analysis/Hayling audit, archived for detail. Its source and commit inventory is retained; where it stated Coach/Njord evidence was absent, the recovered Coach records in sections 1–4 supersede that finding. Chimet is an offshore beacon station, not a shore station. Earlier leg semantics are kept as historical, not interchangeable across repositories. Older specifications, test counts and gaps are not current Coach acceptance.

# 505 Coach — research history, evidence and requirements provenance

**Compiled:** 2026-12-25 (Hawaiʻi)  
**Subject:** why the 505 Coach debrief requirements exist; the investigations, experiments, sources and decisions that led to them.  
**Scope:** `dhagan/hayling-vpp`, `dhagan/505-analysis`, accessible prior 505 Coach conversations, and the recovered research/design documents.  
**Status:** historical research record, not a new requirements specification, implementation plan, or certification of the software.

## 1. Executive synthesis

The project began with a much narrower problem: obtain an actual International 505 velocity-prediction/target-speed polar, preferably measured and supported by primary sources. That proved harder than anticipated. The published polar search found no verified class-approved numerical table, so several alternatives were explored: other dinghy classes, a physics VPP, GPS logs, GoPro telemetry, and championship tracking. The key technical breakthrough was obtaining real TracTrac fleet tracks through the viewer's supported KML export, including the July 2026 Hayling Worlds.

The problem then changed from **"What speed should a 505 sail?"** to **"Where did we lose ground, how much, against whom, and what should we do differently?"** Race 1 and USA 9252 became the proving case. The early top-20 first-beat pilot in the separate 505-analysis repository established the essential discipline: original fixes, boat-specific boundaries, ground-motion metrics, auditability, and uncertainty. The subsequent Hayling VPP work generalized this into starts, course legs, sailing segments, maneuvers, fleet comparisons, race-index/graph artifacts, empirical fleet targets, wind/current estimates and viewer/MCP access.

The latest debrief interview changed the *product*, not the underlying physics: a same-day boat-park coaching report, short, deterministic and grounded in track evidence. Its organizing questions are what worked, what did not, and how to fix it. It answers 42 questions across **Result, Leaders, Conditions, Errors, Habits**. A useful, honest report is the goal; an impressive chart or AI-generated explanation is not sufficient.

Three facts explain almost every major requirement:
1. **GPS is not a full boat instrument system.** Position and time are observed; course/speed over ground are derived; heading, through-water speed, true wind and intent generally require extra evidence or remain estimates.
2. **Race advantage is relative.** A fast boat may sail the wrong side; a good maneuver and a favorable shift may coincide; unequal starts and different progress make naive comparisons misleading. Cohort and reference definitions are part of each answer.
3. **Evidence must survive from raw data to coaching.** Every finding should expose race/boat/leg/event, comparison set, units, time window, input provenance, coverage and confidence. If support is inadequate, say "not enough data."

## 2. How this history was reconstructed

### Repository coverage

| Repository/branch | Retrieved head at time of audit | Reachable commits | Role |
|---|---|---:|---|
| [hayling-vpp / main](https://github.com/dhagan/hayling-vpp/tree/main) | [045bb1ce](https://github.com/dhagan/hayling-vpp/commit/045bb1ce166512aa79f2e6244778df583aecccc0) | 51 | Primary VPP, acquisition, older post-race analysis, merged V2 |
| [hayling-vpp / analyze-race-v2-fleet-viewer](https://github.com/dhagan/hayling-vpp/tree/analyze-race-v2-fleet-viewer) | [5c53effb](https://github.com/dhagan/hayling-vpp/commit/5c53effb815e550235457f315b59f0edcdc0a73f) | 50 | V2 development; integrated wind/current and viewer |
| [hayling-vpp / 505-optimization-handoff](https://github.com/dhagan/hayling-vpp/tree/505-optimization-handoff) | [644d139f](https://github.com/dhagan/hayling-vpp/commit/644d139f9a32f09bc628715b8db6a1ede84cfdf4) | 45 | December 23 research and user interview checkpoint |
| [505-analysis / main](https://github.com/dhagan/505-analysis/tree/main) | [bbf90beb](https://github.com/dhagan/505-analysis/commit/bbf90beb54682315b9a65611df92e15a3ab3cfe4) | 4 | Original top-20 empirical GPS/first-beat subsystem |

The Hayling branches share ancestors: 55 unique reachable commits, not 146 separate changes. Both repositories' recursive trees and commit histories were enumerated by GitHub's API; the four branch trees were not truncated. Relevant research, handoff, architecture, metrics, source, and requirements documents were retrieved by content rather than merely searching their names. The archived appendices identify retrieved versions and links. The two debrief-interview branches (Claude and ChatGPT) are recalled in prior sessions but were not present in either live repository branch listing; direct lookup for `debrief-interview/chatGPT` failed. Do not assume their code has been merged, or create a substitute branch by guessing. No local unpushed branch, Claude/Copilot transcript, deleted Git objects or complete session export was available.

### Session and Library coverage

- October 29 Deep Research [International 505 Dinghy: Polar Data and VPP Modeling](https://chatgpt.com/library?file_id=libfile_05b5e743f448819197d75e72efb6c689&account_id=personal), recovered text; compare with the corrective November 8 repository research history.
- December 3 [505 GPS Performance — design handoff](https://chatgpt.com/library?file_id=libfile_409a0916d24881918ad58d17fc43338b&account_id=personal) and [technical design](https://chatgpt.com/library?file_id=libfile_d8f73165adbc8191a7ab08f237fd5bef&account_id=personal), both recovered in full.
- December 25 [requirements.md](https://chatgpt.com/library?file_id=libfile_95cb8a47e2288191bac8030a94808e16&account_id=personal), recovered in full (113 lines), the latest available evidence of the debrief question set.
- Retrieved conversation context covers December 3 architecture discussions, December 6–8 V2 fleet and performance review, December 23 optimization interview, December 24 requirements audit, and December 25 debrief interviews and correspondence to sailing collaborators. These are recovered excerpts/summaries, not verbatim complete transcripts.
- Repository handoffs and original research documents are stronger evidence of specific dates/methods than recollections. A prior assistant's reported result is not treated as proven merely because it appears in a conversation.

**Evidence tags in this report:** **[U]** recorded user requirement/decision; **[S]** source/data inspected in earlier research and documented; **[P]** proposed method or research lead; **[I]** implementation reported or artifact present; **[T]** earlier test result reported; **[G]** unresolved gap. No new race data analysis, external literature verification, or test execution is represented as having happened during this historical audit.

## 3. Timeline of the project

| When | Research and design change | Evidence |
|---|---|---|
| Oct 29–Nov 8 | Requested actual 505 polars and source links, expanded to synthetic VPP only if inputs support it, then explicitly required major-event tracking. Negative finding: no validated official polar. | Deep Research + [Nov 8 history](https://github.com/dhagan/hayling-vpp/blob/main/505_VPP_Research_History_and_Report.md), initial commit 66f0e7d1 |
| Nov 8–9 | Parallel investigations: GPX, GoPro, comparison classes, theoretical VPP and tracking acquisition. Established that GPS-only cannot support accurate TWA/STW polars. | 8723ed18; workstream status and source files |
| Nov 25 | Real Hayling Worlds TracTrac KML export, 91-boat manifest, route/mark and split evidence; initial local viewer. | ddbc0ea8, f8a558e9, 50d58ca6, 936fa45d; [TracTrac investigation](https://github.com/dhagan/hayling-vpp/blob/main/tractrac/RACE_DATA_INVESTIGATION.md) |
| Nov 25–26 | Separate 505-analysis top-20 first-beat pilot, SQLite provenance, source-fix annotations, exact tack intervals and duplicate replay handling. | [Top-20 handoff](https://github.com/dhagan/505-analysis/blob/main/plan/handoff.tractrac-top20-polar.md), four commits in Appendix A |
| Dec 3 | Explicit user shift to race performance and actionable natural-language coaching. Five subsystems chosen; VMC-first, race/boat/leg/segment/event hierarchy. Competitor survey and broadened open-source source-code audit. | design handoffs, commits fab5d701–f89a20c1 |
| Dec 4–5 | Prior post-race framework produced question-first reports, review/normalization, VMC, course controls, zone observations, flow and evidence maps. Distinction between report availability and verified racing claims. | 51669d3a, 399e37d1; [older handoff](https://github.com/dhagan/hayling-vpp/blob/main/race-analysis-tractrac/docs/handoff.md) |
| Dec 6–7 | V2 focused on actual sailing questions; graph-first structure and fleet race index; MCP/viewer; leg 4 loss investigation drove time-series intra-leg deltas and maneuver overlays. | 89725333, f51c14c5, b7676757, d0b80fb5 |
| Dec 7–9 UTC | User corrected rabbit/gate definitions, expanded all-race viewer, equal-progress time gaps, recovery, fleet wind, empirical fitted targets, tidal-current research; schema version 1.1 and repeatable rebuild. | 4df47f78, 694fb1b9, 2d147262, 38d89d7f, 0d64024b, 8996648b, 5c53effb |
| Dec 23 | Optimization handoff broadened research to commercial/academic/professional sailing, route optimization and transfer from other sports. User narrowed architectural requirements and chose one empirical polar, leader/peer coaching, same-day web tool, developer dashboard and tutorial. | c89b5b79, 0800df07, 899cf791, 644d139f; [optimization handoff](https://github.com/dhagan/hayling-vpp/blob/505-optimization-handoff/plan/505-optimization-handoff.md) |
| Dec 24 | User demanded verification against original design criteria, actual working results/tutorial/dashboard UI, regression across all ten races. PR #3 merged V2 fleet viewer/wind/current with a known existing CI failure. | 045bb1ce; [PR #3](https://github.com/dhagan/hayling-vpp/pull/3); conversation context |
| Dec 25 | Return to requirements interview after several iterations, compare collaborator approaches to debriefs, prioritize natural boat-park language and deterministic evidence-backed answers rather than asking an LLM to analyze raw tracks. | saved requirements.md; recovered session summaries and correspondence |

## 4. Original polar investigation: what was actually researched

The November 8 retrospective is the authoritative corrective historical account of the early Deep Research report. The initial goal was to find a table resembling "VPPs - SAPSailing - International 505 Polar Target Table (Knots)" with 6/10/14/18/22+ kn bands, target upwind/downwind angles and speeds, VMG and reaching values. [U] The user asked for verified, working links and actual data; synthetic modeling was a fallback, not an entitlement to fabricate performance observations.

| Source actually recorded | What it contributed | Evidence weight / limitations |
|---|---|---|
| [International 505 class rules](https://int505.org/about-the-505/resources-for-sailors/class-rules/), [2024 rules PDF](https://www.int505.org/wp-content/uploads/2024/09/Class-Rules.pdf), [hull measurements](https://int505.org/about-the-505/resources-for-sailors/class-rules/hull-measurements/) | Rule-backed lengths, measurements, sail/rig and weight constraints; 5.05 m length used for later boat-length reporting | Primary class sources; 2024 consolidated edition not verified as latest. Rule limits are not measured boat properties. |
| [505 overview](https://en.wikipedia.org/wiki/505_(dinghy)) | Initial broad class specifications | Secondary; not a numeric polar. Early sail-area figures were inconsistent, especially the quoted 44.3 m² downwind/spinnaker figure. |
| [USA 505: Getting Around the Racecourse](https://usa505.org/library/improve-your-505-sailing/getting-around-the-racecourse/) | Qualitative sailing/tactical guidance, polar concept, angle/condition trade-offs | Class coaching guide, not numeric polar table. |
| [North Sails 505 tuning guide](https://www.northsails.com/en-us/blogs/north-sails-blog/505-tuning-guide) | Rig tuning across conditions | Sailmaker guidance, no validated polar. |
| [2018 SAP Sailing 505 Worlds](https://505worlds2018.sapsailing.com/) | Event analytics; historical reported maximum 20.9 kn for POL 8812 | Single anecdotal maximum, no TWA/TWS distribution; does not verify the alleged SAP target table. |
| [Hayling 2026 class tracking page](https://int505.org/2026-505-world-championships-hayling/race-tracking/) | TracTrac event replays | Source for later successful data acquisition; early report had not yet retrieved raw GPS. |
| [Dane Hull, Speed Sailing Design and Velocity Prediction Program](https://www.foils.org/wp-content/uploads/2017/10/Speed-Sailing-Design-and-Velocity-Prediction-Program-Dane-Hull.pdf) | Methodological lead: Moth VPP, tracking and weather | Not a 505 model or proof of 505 performance. |
| [Polar diagram background](https://en.wikipedia.org/wiki/Polar_diagram_(sailing)) | Concept of boat speed as a function of wind angle/speed | General explanation, not boat-specific data. |
| Alleged South African/SAP target table | Motivated a search and appeared in preliminary modeled tables | [G] No verified originating chart, measurement method, year or raw observations. Do not cite the draft numbers as measured. |

The original report suggested a synthetic force/moment balance and tables; it gave uncertainty percentages and mentioned CSV alternatives. The subsequent review explicitly found no reproducible calibrated numerical model, no statistically established confidence intervals, and no finished validated data package. The initial report's 36–38° optimum and knot values cannot be derived reliably from its sparse synthetic grid. Preserve the drafts as historical hypotheses, **do not use them as canonical coaching targets**. The later December empirical-polar decision supersedes this proposed physics fallback for the initial product.

### 4.1 Other dinghy and simulator research (November 8)

The detailed source inventory is [vpp-from-470-49er/DOWNLOADS.md](https://github.com/dhagan/hayling-vpp/blob/main/vpp-from-470-49er/DOWNLOADS.md); it records dates, source URLs, downloaded file hashes, format, access and licensing caveats.

| Source | Finding |
|---|---|
| [IFDCO Flying Dutchman](https://www.sailifdco.com/flying-dutchman/) and [2011 equipment review](https://www.sailifdco.com/fd-equipment-review-2011/) | Useful hull/rig/crew context, trim guides; no numeric FD polar or independently supported performance matrix. |
| [Masuyama & Ogihara, Science of the 470 Sailing Performance, 2020](https://doi.org/10.5957/jst.2020.5.1.20) | Genuine technical article lead; metadata/abstract only, full text unavailable during sweep. No numerical 470 polar verified. |
| [49er class site](https://49er.org/), [tracking](https://49er.org/tracking/), [Paris 2024 tracking](https://paris2024.sailing.org/tracking/) | No downloadable raw Olympic/class track archive obtained. Restricted or dynamically rendered sources are not evidence of nonexistence. |
| [Regatta Game/SailGrib/QtVlm index](https://madinstro.net/rg/polars/POL/index.html), [2018 .pol](https://madinstro.net/rg/polars/POL/rg_49er_2018.pol), [2020 .pol](https://madinstro.net/rg/polars/POL/rg_49er_2020.pol) | Numeric 49er matrices with 37 angle rows and 15 wind-speed columns; units/lineage unverified; corresponding spreadsheets explicitly game-derived. |
| [Tactical Sailing](https://www.tacticalsailing.com/en/games-tips/boats) | Visual 470/49er profiles, simulator/context only; no numeric data retrieved. |
| [Seapilot polar library](https://www.seapilot.com/features/polars/index.html), [BLUR index](https://www.blur.se/boats/), [SailGrib library](https://sailgrib.com/en/apps/sailgrib-wr/aide/routing/choose-your-boat-polar-in-the-400-polars-included/) | Checked public indexes/marketing, access gaps and no validated target-class dataset. |
| [49er top-speed report](https://49er.org/phillips-brothers-break-seiko-speed-attempt/) | Single approximately 24.1-kn reported attempt in specific conditions, not a polar. |
| [VR-Polars](https://github.com/SailorGirl1234/VR-Polars), [ORC data](https://github.com/jieter/orc-data), [ORC certificates](https://orc.org/sailors/active-certificates-database) | Simulator and general VPP/certificate data formats; not validated 505, 470 or 49er performance sources. |

**Effect on requirements:** do not scale 470/49er numbers directly into the 505; keep comparison priors separate; progress from measured evidence to a fitted target only under explicit coverage and calibration gates.

### 4.2 Parallel technical workstreams

| Workstream | What was done | Why it mattered |
|---|---|---|
| [GPX assessment](https://github.com/dhagan/hayling-vpp/blob/main/vpp-from-gpx/ASSESSMENT.md) | 4,513 fixes from Aug 18, 2024; 1 s median cadence, 433 s maximum gap; approximate ground-motion diagnostics | Preserving source/gaps and distinguishing course/heading, SOG/STW. No proof of boat class or wind. |
| [GoPro telemetry](https://github.com/dhagan/hayling-vpp/blob/main/vpp-from-gopro/TELEMETRY_FINDINGS.md), [GoPro GPMF parser](https://github.com/gopro/gpmf-parser) | Two HERO10 Black videos yielded 7,106 and 7,097 points; third unreadable; GPSU packet time, fix status, raw GPSP and estimated sub-second times retained | Additional potential GPS source; not wind or heading. Time-base and boat identity require validation. |
| [Theoretical VPP sources](https://github.com/dhagan/hayling-vpp/blob/main/vpp-theoretical/SOURCES.md), [status](https://github.com/dhagan/hayling-vpp/blob/main/vpp-theoretical/STATUS_SUMMARY.md) | Rule-backed parameters, equations/model scaffold, crew righting-moment calculator; three reported tests | Missing hull lines/hydrostatics, realistic total mass/CG, coefficients, sail shape and field validation. Not a functioning calibrated 505 VPP. |
| [Polar options and plan](https://github.com/dhagan/hayling-vpp/blob/main/vpp-polar-options-and-plan.md) | Separate empirical/physics tracks, data audit, steady interval filtering, held-out calibration | Architecture distinction between observations, model estimates and targets. ERA5 and NOAA NDBC were starting references, not proof of suitable on-course wind. |

## 5. Actual fleet data: TracTrac acquisition

[S] The November 25 acquisition work is the strongest empirical starting point in the historical record. Sources: the [2026 class tracking page](https://int505.org/2026-505-world-championships-hayling/race-tracking/), [TracTrac event 3471](https://www.tractrac.com/event-page/event_20260304_Worlds/3471), [Race 1 replay](https://live.tractrac.com/viewer/index.html?target=https://em.liveserver1.tractrac.com/events/2f630e20-fa12-013e-aa84-04421a259aad/races/a656b180-5787-013f-c3b9-04421a259aad.json) and [2017 TracTrac viewer guide](https://live.tractrac.com/web/TracTrac_Web_Viewer_Tutorial_-_Sailing.pdf). The normal viewer exposes a competitor whole-track KML download and per-control split CSV. Bare replay JSON/MTB requests returned 401; no need to bypass that interface. The viewer's decoded mark samples were captured through its normal session; the raw MTB schema was unverified. Reuse/redistribution terms remain unresolved.

Race 1 observed source inventory:
- 91 manifest entries; 88 nonempty tracks, 159,308 positions, 3 empty. AUS 9257 had only 628 positions. Non-increasing timestamps occurred for 69 boats. All 91 identities/hashes/counts checked against the manifest, not against race-official full coverage.
- USA 9252: 1,816 timestamped KML positions, usually approximately three seconds apart, 12:06:34–13:35:54 UTC July 6, 2026, with two reverse transitions (42 and 39 seconds). Source KML includes positions/times, not explicit vessel heading or STW.
- Viewer supplied unofficial 12:13 UTC signal, not a verified individual gate crossing. Tracking bounds are not start/finish. Seven split tables include Start, Mark 1, Mark 1A, Gate 3, Change 2, Mark 4 and Finish. The Finish `Leg time` is not a finish timestamp. Change 2 static; remaining marks/line endpoints time-varying.
- Course capture included 16,175 mark samples. Use a time-valid mark in calculations; never assume a moving mark is fixed. User later specified Mark 1 + Mark 1A are one rounding, not a separate sailing leg.
- Source files: `tractrac/data/WC-Hayling-2026/` beneath Hayling repo; `race1-fleet/manifest.csv`, compressed KMLs, `race1-course-with-splits/course.json`, `splits/00.csv`–`06.csv`. Earlier documents use pre-reorganization paths without the event directory.
- Event inventory expanded to more TracTrac Worlds/European events in [tractrac-world-urls.md](https://github.com/dhagan/hayling-vpp/blob/main/tractrac/tractrac-world-urls.md); URLs are leads, not a validated multi-event corpus.

**Derived design invariant:** immutable source identity and fix ordinals; UTC, units, explicit duplicate/reversal/gap handling; raw observations separate from derived ground edge metrics; no interpolation across unsupported spans; source permission before sharing.

## 6. The separate 505-analysis repo: the first controlled experiment

This is a crucial predecessor, not an unrelated repo. The Hayling reuse-audit explicitly refers to the 505-analysis baseline `bbf90be` and uses it to inform V2.

### 6.1 First experiment and scope decisions

[U/P] Analyze 20 boats highest at the *first top mark*, not all 91. Use the Mark 1 viewer split `Pos` 1–20 as provisional selection evidence until the mark role is verified. USA 9252 was #7 at that viewer checkpoint. Keep all 91 manifest rows for sample-selection audit, import only 20; don't replace a missing selected boat with the next finisher. This is **not** the later race-finisher or regatta-overall leader cohort.

Use the first beat and optional halves to answer: how many confirmed tacks? How much time was spent on each tack? Where did speed/course vary? This required actual boat-specific beat boundaries and exact tack fix anchors, not a screenshot interpretation.

### 6.2 What the code and handoffs documented

[I] `vpp-from-gps/fleet_polar/` has cohort, tracks, database, ingest, windows, calculate, feedback, annotations, first_beat and local review-server modules; a test suite and synchronized map/speed panel. It uses a versioned SQLite local index and append-only reviewed labels. Actual motion remains computed from original source edges: time-weighted mean SOG = sum(SOG × dt)/sum(dt); circular course statistics; explicit eligibility. These calculations are not a physical VPP solver. Annotation fingerprints and duration/tack-count identities verify reproducibility, not correctness of a human's label.

The handoff reports provisional USA 9252 diagnostics (not verified results): candidate committee/pin line crossing around fix 123 at 12:12:42 UTC, Mark 1 at fix 540, Mark 1A at fix 545; candidate first-beat duration 19:27; five possible turns at fixes 312, 368, 397, 513 and 520; a near-mark direction change at fix 537 potentially a rounding. A non-persisted calculation produced 388 supported speed edges, 6.96 kn weighted mean SOG, P10/P90 6.35/7.65 kn, 4 s unclassified. No confirmed tack-side durations or reviewed beat result was produced. A later V2 gate-start model supersedes the old committee/pin crossing as the individual start reference.

The selected 20 contained 17 tracks with timestamp resets and exact replayed time/coordinate duplicates. No conflicting positions found in that inspection. The Nov 26 correction collapses only exact duplicates for chronological calculations while retaining excluded raw edges. This is why gap/duplicate coverage and source evidence became first-class requirements.

### 6.3 Earlier library audits in the handoff

- **Polarize:** example leg/tack and time-bucket summaries; uses AWA sign for instrument tack detection, unavailable from GPS. Earlier audit identified possible repeated bucket appending and wrong per-field denominator in `analyze_leg` / `average_sample_fields`. Do not directly adopt.
- **hrosailing:** pipeline and held-out validation concepts; default artificial-point insertion, imputation, smoothing and interpolation unsuitable for an auditable raw GPS profile; wind conversion depends on suitable measurements. Later reuse audit examined `cruising.basics.convex_direction` for theoretical optimal directions, only with valid polar and wind.
- Neither had become a runtime dependency or produced an accepted polar.

Sources: [top-20 plan](https://github.com/dhagan/505-analysis/blob/main/plan/tractrac-top20-polar-plan.md), [handoff](https://github.com/dhagan/505-analysis/blob/main/plan/handoff.tractrac-top20-polar.md), [cheatsheet](https://github.com/dhagan/505-analysis/blob/main/plan/tractrac-top20-polar-cheatsheet.md), [implementation README](https://github.com/dhagan/505-analysis/blob/main/vpp-from-gps/README.md), [test suite](https://github.com/dhagan/505-analysis/blob/main/vpp-from-gps/test_fleet_polar.py).

## 7. December 3: from performance telemetry to sailor questions

[U] Recovered design discussions asked to identify rabbit starts, all upwind legs, tacks, gybes, roundings, relative fleet performance and natural-language coaching answers. Examples:
- How did my first upwind leg rank?
- How did my first upwind tack compare?
- Where did I lose most distance to the fastest boats?
- How was the first half of my first beat: at rabbit crossing, just before my first tack, and at halfway by projected progress?

The five-subsystem organization chosen instead of a large list of top-level modules was **Data Management, Race Analysis, Performance Analysis, Review and Visualization, Orchestration**. See [brainstorm architecture](https://github.com/dhagan/hayling-vpp/blob/main/copilot%20brainstorm/README.md), [interfaces](https://github.com/dhagan/hayling-vpp/blob/main/copilot%20brainstorm/interfaces.md), [measurements](https://github.com/dhagan/hayling-vpp/blob/main/copilot%20brainstorm/performance-analysis.md), [question examples](https://github.com/dhagan/hayling-vpp/blob/main/copilot%20brainstorm/post-race-analysis.md).

Definitions adopted or investigated:
- Ground VMC is signed velocity made good toward the next mark, calculated using the ground velocity vector and contemporaneous mark direction. Distinguish from VMG toward the wind axis; a fixed-axis projected-progress metric is yet another explicit reference. Use time weighting, circular bearing methods and coverage.
- Course hierarchy: race → boat → ordered physical leg → sailing segment and maneuver/rounding; a straight segment is not necessarily a course leg.
- A "first half" should normally mean 50% projected progress along an explicit leg axis, not half the time. Report actual method.
- Checkpoints after staggered gate starts can be common UTC, equal elapsed from individual starts, or equal progress. Do not mix these metrics.
- Rank with direction, tie policy, denominator, eligibility, exclusions and source. Distance rank is not necessarily official race place or tactical advantage (laylines and routes differ).
- Estimate lost progress by integrating a stated baseline minus observed projected velocity across a supported window; distinguish entry, turn, recovery, and inferred causes. Counts and speed minima alone are not losses.
- Source-anchored structured responses should precede prose. Detection, metrics, comparison, and presentation independent.

Earlier design proposed human labels and natural-language query conversion; later fully automated production rules replace ongoing operational review but not the use of labeled validation datasets. The latest deterministic debrief supersedes the early idea that a free-form LLM is the analyst.

## 8. Competitor and open-source research — what was actually investigated

### 8.1 Commercial/product landscape (documentation only unless noted)

The December 3 [software landscape and Python reuse report](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/docs/copilot%20brainstorm/software-landscape-and-python-reuse.md) explicitly called its feature descriptions leads; no independently tested parity established. December 23 requested more investigation, particularly Njord and SailViewer.

| Product/link | Areas examined or identified for investigation | What cannot be claimed |
|---|---|---|
| [SailViewer](https://ib-sailing.com/sailviewer/), [learning docs](https://ib-sailing.com/learn/) | Race cutting, maneuvers, interval comparisons, recovery/loss concepts; central design benchmark | Proprietary code not inspected; arbitrary spatial slicing, rabbit logic, exact baselines and feature parity unverified. |
| [RaceQs](https://raceqs.com/race-analytics/) | Replay, tack/gybe and handling comparison | Export and exact event boundaries unverified. |
| [TackTracker](https://tacktracker.com/web/solution/analysis) | Fleet and leg metrics, playback | Moving-mark VMC and gate support unverified. |
| [SailSix](https://sailsix.com/) | VMC/mark, maneuver and recovery comparisons | Formula and time-matched mark semantics not verified. |
| [SAP Sailing Analytics](https://www.sapsailing.com/) | Race/leg starts/gaps, comparative analytics | Export and synchronization not verified for our use. |
| [TracTrac](https://www.tractrac.com/) | Fleet tracking/replay/course; successful KML and split exports as described above | Not an established full coaching engine or verified raw-data license. |
| [Kwindoo](https://kwindoo.com/), [Vakaros](https://www.vakaros.com/pages/race-tracking), [Sailmon](https://sailmon.com/) | Tracking/instrument-based metrics and replay | Which features work from GPS alone unverified. |
| [SailFrames](https://sailframes.com/) | Race analytics and maneuver/leg presentation | XGSail is described as a fork; do not count marketing as separate verified source-level implementation. |
| Njord Analytics | Explicit December 23 research agenda target | [G] No primary-source feature audit was retrieved in the earlier upstream checkpoint; superseded by the 505 Coach records in sections 1–2 above. |

Comparison criteria were import/export, raw tracks and course history; individual gate start; arbitrary progress intervals; VMC/VMG; event detection/recovery; common-time versus equal-progress comparisons; replay/chart sync; provenance/confidence; licensing/API and costs. Those criteria themselves shaped the viewer and question requirements.

### 8.2 GitHub source-level investigation (December 3)

[S] The broadened search used eight terms: sailing analytics, sail racing, regatta tracker, tack gybe, VMC sailing, sailing telemetry, GPS sailing, sailing race analysis. It returned 234 raw results before deduplication; some result sets capped at 50. Trees of 12 additional candidates and source of 9 were inspected, with public web discovery as well. This was an explicitly bounded search, not an exhaustive census. The initial ranking changed after discovering better sources. Original reports and correction: [GitHub research](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/docs/copilot%20brainstorm/GitHub%20research.md), commits 3983596f, e8930e90, f89a20c1.

| Historical priority | Repository and inspected capability | Relevance/limitation |
|---:|---|---|
| 1 | [XGSail](https://github.com/FForzano/xgsail): wind-independent candidate detector, classification, steady intervals, geodesy, outliers, recovery, mark candidates and tests | Best broad technical reference. Apache-2.0 inspected; 90% entry-speed recovery is not distance loss; centroid start is not rabbit; sample-count windows unsuitable unchanged for ~3 s tracks. |
| 2 | [Goli VKX Tack/Gybe Analyser](https://github.com/Goli-design/vkx-tack-gybe-analyser/blob/main/maneuver_app/core.py): detect_maneuvers, calculate_metrics, _integral_m, qualification, annotations | Promoted for maneuver-loss integration. VKX hardware/estimated wind inputs and license need validation. |
| 3 | [MattyResearch SailAnalyser](https://github.com/MattyResearch/SailAnalyser): manoeuvreIdentifier, tackAnalysis, straightLineAnalysis | Real Python analysis and spline-based segmentation. Weather inputs, interpolation behavior and license unverified. |
| 4 | [7seas-telemetrics](https://github.com/pishi-ishi/7seas-telemetrics): GPX, COG changes, sampling and interpolation | MIT inspected; GPS angle-only tack/gybe labels ambiguous. |
| 5 | [Sail Racing Telemetry Analytics Demo](https://github.com/mawagoner/sail-racing-telemetry-analytics-demo): compare_boats, recovery time, detect_maneuvers, progress_vmg | Candidate comparison/reporting method, demo data and semantics not validated. |
| 6 | [gpx-player](https://github.com/kirienko/gpx-player): multi-track replay, speed/distance frames | MIT inspected; playback, not race semantics. |
| 7 | [OptimalVMC](https://github.com/awarmack/OptimalVMC/blob/master/optimalPerfFunctions.R): getVMC, optvmc | Mathematical projection and theoretical target with wind/polars; R code, not GPS fleet pipeline. |
| 8 | [CraccTracc](https://github.com/FDbomb/CraccTracc): true-wind-angle maneuver classifier | Wind dependent, event windows TODO, GPL obligations. |
| 9 | [SailingTrack](https://github.com/patrick-bobbitt/SailingTrack): TrackAnalyzer and course changes | Generic geometry mostly overlaps project. |
| 10 | [regatta-tracker-interpolation-research](https://github.com/vgbhj/regatta-tracker-interpolation-research): benchmark_method and holdout | Candidate test methodology for time-aligned checkpoints; no Hayling error measurements made. |
| 11 | [SailingAnalysis](https://github.com/FelipeSBarros/SailingAnalysis): MovingPandas/maps/ETL | GIS infrastructure, incomplete sailing analytics. |
| 12 | [GPSLeewayAnalysis](https://github.com/AlexMarinelli/GPSLeewayAnalysis): upwind segmentation, smoothing | Needs wind/heading for leeway; cannot infer leeway from these tracks. |
| 13 | [garmin-sailing-mcp](https://github.com/vinicius-saraiva/garmin-sailing-mcp): individual track/map/weather | Not fleet/championship semantics. This is a third-party reference, distinct from Doug's separately named repo. |
| 14 | [SailGP Data Challenge](https://github.com/DrSailGP/SGP_Data_Challenge) | Correction: notebook asks useful VMC, leader-distance and tack questions but nine code cells were empty. No implementation to copy. |

Other discovery-only candidates included open-sail-tracker, Vakros-Atlas-Sailing-Analytics, FleetVision, tack-and-gybe-frontend, veloce-sailing-telemetry, SAP/sailing-analytics (Java), sailraceiq and sailtrack. Earlier shortlist also noted 2000-sail-polars (instrument streams), gweatherrouting, madegood, sailing-assistant. Links and file-level inventory in source report. No third-party tests were executed in *this December 3 survey* or third-party code copied then.

### 8.3 Subsequent reuse audit (distinct from survey)

The later [Race V2 reuse audit](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/docs/reuse-audit.md) documented the actual reference revisions: XGSail b4ba5ed, hrosailing c5ac756, polarize c6a9816, 505-analysis bbf90be plus local changes, Hayling 399e37d. It reports 45 XGSail worker tests, 5 candidate-beat tests, 14 post-race-performance tests passing. Those are earlier scoped runs, not on-water validation. Key findings:
- XGSail lower-level detector can generate unknown-type turn candidates without wind; full GPS-only session pipeline skips maneuvers/legs without wind. No-wind defaults like reaching/zero VMG are inappropriate for our evidence contract.
- Five-sample smoothing / 25-sample refinement are not fixed seconds; adapt to timestamp cadence and compare against held-out events. A wind-axis hint based on double-angle course distribution has a 180-degree ambiguity.
- XGSail recovery returns values even for missing or censored support; V2 must explicitly distinguish recovered/censored/unavailable.
- Existing post-race `summarize_intervals` provides source-linked time-weighted SOG and moving-mark VMC; reuse tested invariants; don't confuse theoretical HROsailing convex-hull route selection with proven routes.
- Existing `estimate_maneuver_progress_loss` integrates fixed-axis reference progress for a supported reviewed event, not an automatically isolated cause. Need consistent comparison windows and no double counting.
- Existing five-zone efficiency method observed progress/chord distance in a fixed reviewed corridor, but could not claim favorable side or physically optimal route. Real moving marks and unequal boat speed confound it.

## 9. Older post-race analysis and emergence of V2 (December 4–7)

The `race-analysis-tractrac` generation produced a rich question matrix, capability register, algorithm/architecture references, review bridge, source-backed diagnostics and meaningful human-readable intermediate checkpoints. See [software requirements](https://github.com/dhagan/hayling-vpp/blob/main/race-analysis-tractrac/docs/software-requirements.md), [question matrix](https://github.com/dhagan/hayling-vpp/blob/main/race-analysis-tractrac/docs/post-race-question-matrix.md), [question evidence](https://github.com/dhagan/hayling-vpp/blob/main/race-analysis-tractrac/docs/post-race-question-evidence-map.md), [algorithm reference](https://github.com/dhagan/hayling-vpp/blob/main/race-analysis-tractrac/docs/post-race-algorithm-reference.md), [capability register](https://github.com/dhagan/hayling-vpp/blob/main/race-analysis-tractrac/docs/post-race-capability-register.md). [T] Its historical baseline reported 347 Python tests, 346 passed/1 opt-in skip, 12 JS passes; opt-in separately passed. Later edits/CI mean this is not a present green status.

The older implementation could calculate ground metrics, explicitly reviewed course/leg/event comparisons, distributions, provisional candidate controls and zone observations. It was deliberately conservative about unknown physical boundaries and intent. Yet it generated too many diagnostic outputs without directly answering sailing questions. V2 focused on a graph-first contract: ordered race/boat/leg/segments/maneuvers with evidence plus a fleet index of original edges, marks and rankings.

### 9.1 Index/graph versus presentation

The [V2 requirements](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/plan/requirements.md) and [schema design report](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/plan/data-schemas-design-report.md) document the split:
- Race index: all boats, original-source edge references, rankings, controls and mark samples; fingerprints/invalidation. Initially large JSON (~536 MB across ten races) and wind overlays (~1.31 GB) according to December 7 report. Not meant to duplicate every derived sailing event.
- Race graph: one boat's or a fleet's interpreted racing chronology, legs, segments, event windows, wind and performance summaries; source-backed node IDs. Two graph builders of different shapes historically shared one schema identifier; V1.2 cleanup proposed one producer and common validation.
- Thin MCP API and browser viewer compose results, not invent metrics. V2 initially standard-library/local-data focused.
- December 23 reopened architecture evaluation: JSON/Parquet/DuckDB/Xarray/Python are alternatives to compare, not a choice yet. A developer dashboard must expose build inputs, outputs, links, schemas, dependencies, tests, change impact and reproducible walkthrough.

The [V2 viewer](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/viewer/README.md) and [MCP README](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/mcp-server/README.md) document pickers, replay, course overlay, event-order tables and polar, plus fleet comparisons. Do not equate these with the full December 25 debrief application.

### 9.2 The Race 1 Leg 4 diagnostic: why intra-leg deltas became required

[U] Doug wanted a chart answering *where* within a leg ground was lost in boat lengths and whether maneuvers coincided. A leg total was insufficient. The [intra-leg design](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/plan/intra-leg-fleet-delta-design.md), first committed b7676757, distinguishes:
1. elapsed leg time,
2. change in passage time gap between two controls,
3. synchronized relative markward-distance change.

Proposed fixed cohort: up to ten boats immediately ahead at the previous control and a separately reported group of top ten race finishers. Hold peers fixed, ensure compatible coverage, and compare at supportable common times. For same-mark gap (g = d_{target} - median(d_{peers})), cumulative gain in boat lengths = `-(g(t)-g(t0))/5.05`. Positive is gain; negative loss. The 5.05 m convention is explicit. Segment/maneuver overlays are linked to event and source-edge IDs; overlapping windows must not be independently summed. Equal-progress time gaps are another metric.

[S/I] The later handoff's actual provisional example says the purported ~60 or 88-second Race 1 Leg 4 loss was **not** in the available splits: USA 9252 631 s, 23rd of 81, fastest AUS 9278 593 s (38 s faster); median ten ahead 613.5 s (17.5 s faster), top-ten finishers 609.5 s (21.5 s faster). Leg 3 had a 96 s fastest-boat gap. The estimated 13:09:01–13:09:22 gybe-type window coincided with 10–17 BL unfavorable changes against supported individual peers, entry 10.4 kn and minimum 7.1 kn; not a causal or whole-cohort measure. Full-cohort simultaneous support absent; downwind distance-to-mark swings with gybe geometry. This is the reason to show adverse slope windows, confidence, peer IDs and separate time-gap metrics. Do not repeat "lost 88 seconds" as a fact.

## 10. Gate starts, maneuvers, wind, current and empirical targets

### 10.1 Gate starts — requirements driven by actual 505 sailing

Early versions treated the viewer's pin-to-committee line as a candidate crossing and inferred rabbit identity by port-run geometry. The user corrected this: starts are through a **moving pathfinder/gate launch**, which opens when the launch passes the limit mark; not a normal fixed-line gun. The opening search is around the course signal, last close approach of gate launch to stationary limit mark; search the individual crossing within approximately four minutes/actual gate-open window and passing astern on starboard. The tracked course labels appeared swapped relative to sailing terms: moving "PIN" is launch-associated, nearly stationary "Committee Vessel" corresponds to limit mark. Verify by behavior/evidence, not labels alone. Gate launch proximity to actual pathfinder and port run provide cross-checks.

[S/U] [Pathfinder list](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/plan/pathfinders.md) supplied by Doug from event published information: R2 GBR 9215, R3 RSA 8725, R4 USA 9252, R5 AUS 8801, R6 GBR 9283, R7 GBR 9232, R8 USA 9179, R9 USA 9228, R10 GBR 8935; R1 unverified, candidate AUS 9278. Prior-race 10th finisher or next eligible is a useful rule, but R9/R10 differ from unofficial split order; verify sailing instructions and official results. Race 7 pathfinder has missing track evidence; Race 10 port run shorter than initial threshold; Race 6 course file signal date conflicts with actual tracks. Track gate launch independently when possible.

[P/I] [Gate plan](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/plan/pathfinder-gate-start-plan.md) and late commits 2d147262/38d89d7f document closest approach/CPA, bounded search, gate timings, start/recovery, per-race/per-boat event. Race 1 opening about 58 s earlier than unofficial viewer signal in that experiment; the persisted draft USA 9252 start around 12:12:41.6 is provisional, not official. Rules for early/late entry, readiness and first two minutes depend on those boundaries. Avoid OCS allegations from a signal difference. Separate race-level gate from each boat's individual start.

### 10.2 Maneuver and course performance

[U] Need all tacks and gybes, distinguish execution/recovery, excess count and tactical choice/location. For roundings, approach/turn/exit, wide in/slow out and downwind gate choice. More maneuvers may reflect a correct tactical decision; fewer is not necessarily better. V2 [metrics plan](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/plan/metrics.md) and [graph schema](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/docs/graph-schema.md) document conditional ground-course/wind proxies, provisional type, reservations for uncertainty, baseline and surrounding conditions. A genuine boundary-straddling event remains unassigned rather than creating false precision.

For an execution estimate compare pre/entry speed, turn and recovery against nearby clean sailing or matched comparable events; report baseline, duration, raw m and BL, available sample support and whether recovered/censored. Compare tactical cost separately (number/position of maneuvers, heading shifts, fleet progress). Track evidence cannot directly observe steering intent, sail trim, shadowed air or cause.

### 10.3 Wind and tidal-current research (actual experiments, not generic ideas)

Inputs: committed Chimet offshore-beacon station CSVs July 6–12, under `tractrac/data/WC-Hayling-2026/weather/Chimet_2026-07-06_to_2026-07-12/`; fleet tacking geometry; course axis; current-model downloads. Chimet is remote context, not wind on every boat.

- **Fleet wind direction** used median port/starboard upwind courses, their bisector in 2-minute bins, Chimet fallback. Race estimates differed from station around 5–12° in historical handoff, and some from course axis by >8°. After current correction, use water-relative course proxy. A fleet-derived estimate confounds boats' choices, leeway and local wind; not directly measured.
- **Local wind experiment** used neighboring tracks at same time/location. Experimental alternative and narrow-median variants were not selected; 351 experiment outputs reportedly deleted after approval; no committed archive from which to reconstruct all results. Local wind remains a possible field option. No validated spatial wind strength reconstruction.
- **Open-Meteo** [marine API](https://marine-api.open-meteo.com/v1/marine), global Copernicus 1/12°, 8 unique cells. Experiment over-corrected tack speed asymmetry/reversed signs. Source normalizer uses units from response, including km/h conversion where applicable.
- **Copernicus Marine** North-West Shelf model Met Office AMM15, 1.5 km, 15-min, dataset identifier `cmems_mod_nws_phy-cur_anfc_1.5km-2D_PT15M-i`, east/north components uo/vo, converted to knots and flow-to direction; 91 cells, 10:00–17:45 UTC. Reported tides ~0.3–0.8 kn. Historical mean upwind port/starboard VMG gap top-10 nine races 0.28 → 0.10 kn; 18 kn 45° polar gap 1.47 → 0.66 kn; downwind gap worsened 0.54 → 0.61. Race 2 upwind gap also worsened, and Race 6 missing legs. Model correction is promising, not measured current at each boat.
- Provenance and implementation: [current source adapter](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/race_pipeline/current_sources.py), [December 8 handoff](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/plan/handoff-2026-12-08.md), [wind/current plan](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/plan/current-in-graphs-plan.md), [graph diff](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/docs/graph-change-v1.1.md). Model source JSON snapshots: `current-2026-12-08T075518Z.json`, `current-2026-12-08T082148Z.json`; raw downloads as reported in handoff.
- Wind-relative VMG and conditional sailing classifications can change with environmental correction. SOG, COG, geometry, markward VMC, original leg times and observed positions should not change just from subtracting current. Estimate water velocity vector = ground velocity minus current vector; distinguish estimated through-water course from actual measured heading. Store method and uncertainty.

Windy/other wind sources were mentioned in later orchestration context but I found no equivalent validated source dataset/primary-source audit beyond Chimet, fleet geometry and the current providers in the recovered branch artifacts. Do not assert they were integrated without evidence.

### 10.4 Empirical polar evolution and why the final product wants just one

1. First 505-analysis pilot: top-20 at first mark, course-ground profile only, no true-wind polar.
2. Early V2: top 20 **race finishers**, steady sailing and station wind bands, exclude unresolved first leg and maneuvers; fully labeled ground proxy.
3. December 8 first fleet target: top 10 race finishers, each p90 SOG per angle bin, mean over ≥3 boats, bands 6/9/12/15/18 ±1.5 kn, station wind speed and 2-minute fleet direction, smoothing and monotonic rule. [Polar notes](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/plan/polar-notes.md) identify an unphysical too-flat slope and tangent optimum stuck at minimum angle. 18 kn band had only R1/R2, 19 boat-race contributions, not 19 independent boats across many conditions; large tack asymmetry; reaching data sparse.
4. v1.1 fitted target polar (commit 0d64024): compare each boat-race only to itself so changes in angle aren't just different boats in bins, smooth per-side fitted curves only where data exist, current correction, lead boat's chosen upwind angle used as reference; tangent optimum still not identifiable (40° edge). The proposed "true target" remains a conditional empirical benchmark. Per-boat heading/water speed and wind-sensor data absent. [HANDOFF](https://github.com/dhagan/hayling-vpp/blob/main/analyze-race-v2/HANDOFF.md).
5. December 23 user decision: **one empirical polar diagram**, initially Hayling only; no separate physics or stretch target in initial coaching product. Use overall leading 10–20 boats identified from published regatta standings plus race-specific benchmark from published race results. Exact N and eligibility rule open; do not silently reuse first-mark selection or unofficial GPS finish selection.

Historical validation examples to keep distinct:
- R1 USA 9252 target comparison previously reported leg 1 52° at 7.3 kn against target 51° at 8.0 kn (91%), leg 4 133° at 13.7 kn vs 136° at 14.1 kn (98%). Model-derived and not independently checked during this audit.
- R8 Leg 4 example in handoff (not R1): long port gybe at reported 5.2 kn, boats ahead 7.0–7.3 kn middle/right, loss estimated ~44–49 s. R4 Leg 4 net time gaps ~0. Do not conflate cases.
- Target diagram radius speed vs angle, VMG projection not same as speed. The polar must show units, data coverage, sample counts, comparable conditions, fitting choices and unknown zones.

## 11. December 23: broader optimization research agenda and user decisions

The [505 Optimization session handoff](https://github.com/dhagan/hayling-vpp/blob/505-optimization-handoff/plan/505-optimization-handoff.md) is unusually important because this planning branch diverged before late v1.1. Historical statements about unresolved gate crossing or absent current refer to its earlier snapshot dd70f52e, not necessarily main after PR #3. It explicitly says **research broadly before architecture, challenge assumptions one question at a time, planning only, no unapproved implementation/merges**.

The expanded research agenda included:
| Topic | What was requested/considered | Status in recovered evidence |
|---|---|---|
| Commercial coaching | Njord Analytics and SailViewer, fleet comparisons, starts, losses, polars, wind and coaching UI, compare actual functionality | SailViewer documentation prior survey; Njord primary sources subsequently recovered in 505 Coach (sections 1–2); direct product testing still open |
| Targets | Physics VPP, empirical fleet polars, dynamic targets, matched peer benchmarks and uncertainty | Earlier VPP/empirical experiments done; eventually user chose one empirical polar |
| Maneuver optimization | Execution/recovery, excess count, tactical location/timing, mark rounding | Implemented estimators and design evidence above, causal isolation still open |
| Rabbit optimization | Reconstruct individual starts, entry speed/acceleration, early/late strategy vs execution | Significant V2 work; official rules/coverage issues remain |
| Route / decisions | Stochastic dynamic programming, Monte Carlo, reinforcement learning, neural networks, standalone LLM and LLM + computational optimizer; prospective replay vs hindsight counterfactual | [P] research leads, no recovered benchmark implementation or validated optimal route |
| Academic/pro sailing | America's Cup stochastic/neural forecasting, Olympic 49er/49erFX GPS studies, Paris venue wind modeling, Cornell sailing optimization prototype, Swiss Olympic digital twin, physics-guided graph neural networks for marine wind | [P/G] named research leads, no verified paper citations or results recovered. The 470 paper and Dane Hull are separate actually cataloged leads. |
| Other sports | Transferable motorsport telemetry and comparative methods from other sports | [P] proposed literature/feature review, not documented completed research |
| Data architecture | Compare event graph/lookup with alternatives; JSON, Parquet, DuckDB, Xarray, Python | [P] candidates, not finalized decisions |
| Personal source data | Read-only Google Drive Personal 505 folder only | [G] prior access not verified; no wider personal drive scan occurred |

The user then set the product direction: same-day reusable web coaching, one race first then regatta aggregation, only Hayling as initial polar corpus, evaluate existing implementation independently rather than blindly inherit; condition-specific targets and leading-cohort comparisons; evidence-based likely headers and speed/pointing tradeoffs; ask sailors about intent. Required developer dashboard/tutorial with components, artifact lineage, schemas, tests, dependencies and reproducible change walkthrough.

Important distinction: broad research agenda does not establish that the papers, methods or product features were actually read/tested. This record deliberately leaves them incomplete rather than manufacturing citations.

## 12. December 24–25: requirements consolidation

December 24 user requested verification against initial design with working results and tutorial/dashboard UIs, functional not placeholders, tests across ten races and concrete gap closure. A prior audit summarized ten coarse requirements (R01–R10): replay, fleet benchmark, leg and intra-leg loss, wind/current, maneuvers, gate starts, ranked coaching, same-day workflow, GPS-only function, developer tools. The earlier audit described 1 verified, 4 partial, 5 outstanding; not a new audit today. The merged v1.1 code demonstrably has more wind/current and polar infrastructure than the older snapshots; don't confuse the existence of that infrastructure with a fulfilled debrief or validated recommendations. PR #3's merge commit records the existing stale course-control-report CI failure retained on both sides.

December 25 debrief interview replaced generic product feature lists with sailor-facing answers. Prior session recap says Claude interview established coaching voice, evidence-first, 42 questions, deterministic language and losses in boat lengths, paused after a gate-start rule; ChatGPT was asked to revisit the interview independently and invite collaborators to propose alternative debrief outlines. The exact branch contents were not recoverable here; the saved requirements file is.

### 12.1 Traceability crosswalk: latest requirements (all 42 question IDs)

The following crosswalk maps the recovered requirements to historical work, not a claim that each question is solved. "Established foundation" means at least a method/source exists; it is not a verified ready-to-use answer.

| IDs / coaching questions | Research provenance and analytical obligation | Evidence gaps |
|---|---|---|
| **R1** result/place/time behind winner and place/gap at each mark | TracTrac control splits and fleet index, published official results; control passage-time evidence | Separate unofficial splits from official results and individual crossing/finish; match identities |
| **R2–R3** start and first two minutes | User gate-start rules, CPA, start speed/recovery, common UTC vs elapsed-since-gate peer comparisons | Gate open/close and valid individual crossing; Race 6/R1/R7 gaps; define rolling/clean-air inference |
| **R4** first beat | 505-analysis top-20 pilot, source-linked tack intervals and projected-progress checkpoint report | Validate run boundaries and first tack; use new leader cohort policy |
| **R5** top of the cone | Race mark/layline geometry, tack/approach segments, favored-side/efficiency framework | Define top-of-cone precisely; dynamic mark/wind/leeway uncertainty |
| **R6** mark roundings | Multiple-control rounding and approach/exit windows; Mark 1+1A one rounding | Review event boundaries, comparable approaches and reference cost |
| **R7–R8** upwind/downwind | Ground VMC, wind-relative VMG, conditional tack/gybe states, fitted empirical polar/current research | Wind proxy, downwind low confidence, sparse reaching support, exact peer benchmark |
| **R9** our tacks/gybes | GPS candidate detector, XGSail/Goli/Matty source study, recovery and loss windows | Classification accuracy, coverage/recovery censoring and exact count |
| **L1** leaders gate early/late | Gate launch/individual crossings and leader cohort rankings | Official eligibility and comparable start-time grouping |
| **L2–L3** side and where leaders gained | Five-zone frame, time-matched/fixed peer deltas, equal-progress comparisons | Favorable side ≠ cause; normalize performance and moving marks |
| **L4–L5** leaders' top cone and number of tacks/gybes | Segment/rounding hierarchy and maneuver comparisons | Layline definition, qualified event detection |
| **L6** which gate leaders took | Gate 3P/G3S timed mark samples, route order | This means **downwind gate**, not start gate; verify side/mark mapping |
| **L7** same way on second beat? | Course leg mapping and per-side spatial statistics | Distinguish course change, starting positions, missing tracks |
| **C1** wind strength and build/drop | Chimet station time series, condition bands | Remote station only, no direct local wind strength |
| **C2** wind direction/shift | Fleet median upwind tack bisector and Chimet fallback, time bins/lift-header data | Distinguish inference from measurement; uncertainty/current/leeway |
| **C3** more wind on which side? | Proposed spatial/local wind and fleet comparison research | Cannot infer wind strength uniquely from speed, tide and boats; no validated spatial wind estimator |
| **C4** tide direction and favored side | Open-Meteo vs Copernicus AMM15, current fields and water-motion estimate | Model resolution/validation, downwind/R2 discrepancy; likely benefit not proven cause |
| **E1** late or slow gate | Gate timing, entry speed, start acceleration vs comparable leaders | Official gate semantics, threshold calibration |
| **E2–E3** got rolled / tacked away early | First-two-minute relative progress and first maneuver/peer locations | Dirty air/forced intent unobserved; ask sailor, distinguish evidence from explanation |
| **E4** sailed headers | Fleet wind and lift/header logic, time on each tack and current-corrected COG | Wind estimate resolution, shift threshold and uncertainty |
| **E5** tacked too much | Maneuver count vs comparable boats, execution loss and tactical benefit | Number alone not evidence of mistake; account for race context |
| **E6** banged a corner | Fixed-frame zones, side/layline/track progression research | Define corner/when inappropriate, compare conditions |
| **E7** too low or pinching | Empirical target speed-angle/VMG trade-offs, within-boat fit | Optimum poorly identified, compare similar conditions and don't call proxy true heading |
| **E8–E9** overstood / extra tacks at top | Top-mark approach and maneuver evidence, geometry/layline research | Layline uncertainty, time-valid marks, robust thresholds |
| **E10** wide in or slow out | V2 rounding/maneuver profile and peer progress; early SailViewer/Goli investigations | Approach comparability, recovery baseline |
| **E11** wrong downwind gate | Gate 3 mark choice, relative progress and course-side comparison | Counterfactual alternatives and traffic unavailable, no causal claim |
| **E12** run too high or too low | Downwind empirical polar and VMC; gybe geometry cautions | Downwind current/angle low confidence and sparse data |
| **E13** too many gybes | Event count, gybe loss, elapsed and relative-progress comparisons | Tactical benefit vs handling/time cost |
| **E14** went wrong way on run | Side comparison, reference-track research, matched peers | Observed better route is not necessarily available to us at decision time |
| **E15** slow tacks/gybes | XGSail etc., entry/turn/recovery, explicit integrated reference loss | Same-basis comparison, stable event boundaries |
| **E16** costliest mistake | Intra-leg hotspots in BL, passage-time gap, independent episode ranking | Don't double count overlapping losses; causal attribution and comparison validity |
| **E17** how to fix it | Evidence-first coaching prioritization and actionable practice | Fixed rules/intervention guidance not recovered; ask about intent, not free-form causal narratives |
| **H1–H3** repeated mistake, largest cost, improvement/deterioration | Across-race normalization, same measure with conditions/supported cohort; recurring loss patterns | Need comparable evidence across all ten races, handle missing legs/R6 and selection bias |
| **H4–H5** what works consistently and next practice | Positive/gain evidence plus repeated high-impact deficits | Robust multi-race support, stable deterministic recommendation rules |

Count check: Result 9 + Leaders 7 + Conditions 4 + Errors 17 + Habits 5 = **42**.

User's output contract in the recovered `requirements.md`: one short line per answer in boat-park language; columns Question, Answer, How we know, How sure. Confidence: High, Medium, Low or Not enough data. Example "Did we gybe too much? Yes, 3 to their 1" is explicitly illustrative, not a measured finding. Code measures tracks and fixed rules pick words; same race gives same debrief. The specification file should say how each question is answered and tasks file how to build it; neither latest branch file was recovered. This report must not invent their contents.

### 12.2 Cross-cutting requirements and their origins

| Requirement area | Historical reason and evidence |
|---|---|
| Same-day useful coach, race then regatta | Dec 23 optimization handoff; Dec 25 report should work in boat park, not require manual interpretation of 100 charts |
| GPS-first, environmental context optional and explicit | Nov GPX/GoPro and TracTrac work prove why instrument-only assumptions fail |
| Fixed, published leader cohort plus comparable nearby boats | Original top-mark pilot evolved into ten-ahead/finishers comparisons and then official/regatta leader policy |
| Events + intra-leg gains/losses in BL | Dec 6–7 Race 1 Leg 4 user request and design; 5.05 m conversion and time/space distinctions |
| Replay and visible evidence | Early review UI, competitor replay scan, V2 viewer/MCP; debrief answer links to underlying tracks/windows should be reproducible |
| Automated production | Dec 8 user decision no review mode; separate validation labels remain important. Deterministic rules in Dec 25 requirements |
| One empirical target polar | Failure to find validated official data; poor early synthetic/stitched curves; Dec 23 narrowed scope |
| Wind and current inference with unknowns | Chimet limitations, real Copernicus vs Open-Meteo experiments, fleet wind uncertainty |
| Tests and regression | User repeatedly insisted on unit tests, result regression, all-race evidence and human-readable checkpoints; stale CI failure cannot be ignored |
| Developer dashboard/tutorial | Dec 23–24 requirement to see modules/dataflow/lineage and reproduce a spec change months later; not satisfied by a mere README or mock UI |

## 13. What changed, what remains unresolved

Use this precedence for current planning, without overwriting historical artifacts:
- Dec 25 saved debrief question architecture and deterministic output supersede an earlier generic NL query/product concept.
- Dec 23 user decisions guide initial product architecture and official leader selection. Earlier research cohorts demonstrate methods but are not interchangeable.
- For existing V2 implementation state consult main after PR #3 and v1.1 handoff, not the older 505-optimization-handoff worktree snapshot. For latest product requirements consult the debrief files.
- GPS ground metrics remain directly traceable; estimated current-corrected values and fleet wind are not directly measured. Original synthetic polar tables are not validated.
- Earlier human review workflows are valuable validation/reference examples; later fully automated operational workflow must stand on independently tested algorithms and expose uncertainty, not require sailors to label every race manually.
- Historical tests are evidence of unit-level behavior, not proof of correct race outcomes. V1.1 handoff reported rebuild 383 main OK, 16 viewer OK, 22 JS pass, 12 MCP OK and byte-for-byte graph reproduction at the time. Dec 24 main merge explicitly retained a stale course-control report failure. No suite was rerun here.

### Remaining research and verification backlog

| Priority | Gap / proposed next research | Deliverable when verified |
|---|---|---|
| P0 | Recover missing Claude/ChatGPT debrief branches and exact interviews/specification/tasks, local worktree/agent transcripts and any unpushed changes | Requirement decision log with exact rule IDs, dates, citations and commit lineage |
| P0 | Official event results, sailing instructions and pathfinder/limit-mark rules, race 6 timestamp mismatch | Official sailing metadata and identity crosswalk; no guessed cohort/start |
| P0 | Track coverage and loss math; regression for each race, especially R1 L4 and R6 | Reproducible per-race evidence summaries, support flags, comparator/time/progress checks |
| P0 | Validate maneuvers, roundings and gate crossings against independent labeled examples and timing uncertainty | Held-out precision/recall, timing/error, censored cases; stable acceptance thresholds |
| P1 | Condition-sensitive empirical target, uncertainty, parity of graph/polar fallback semantics | One auditable polar, sample/boat-race counts, held-out validation; no unsupported optimum |
| P1 | Local wind/tide and favored-side inference | Compare alternative models and independent evidence; explicit causal ambiguity |
| P1 | Fully research SailViewer/Njord and commercial sources with evidence per feature; examine verified Olympic/AC papers | Primary source URL, title/authors/year, data, exact method, transferable limits and status |
| P2 | Counterfactual route optimization vs prospective replay; compare stochastic DP, Monte Carlo, RL, neural and LLM+optimizer honestly | Explicit future-information boundary, same inputs, benchmark metrics, reliability/compute cost; no optimality claims without evidence |
| P2 | Architecture evaluation and developer tutorial/dashboard | Traceable schema/contract choice, module/data dependency graph, reproducible one-race build and test/change-impact walkthrough |
| P2 | Deterministic answer rulebook and practice prioritization | 42 question rules with input requirements, fallback, confidence threshold, supporting race/event IDs, no double-counting |

The research record is intentionally useful for future work: the next engineer/coach should read the December 25 question set, this history, the relevant primary handoff and source audit, then decide what evidence must be generated rather than repeating an assumption.


## 14. December 27: judging a race from tracks alone

Every number here comes from the ten built Hayling races. **They come from test scripts, not yet from `sh run.sh`**, so treat them as findings to rebuild in the tool, not as report results. BL is boat lengths of 5.05 m. "You" is USA 9252. "Top ten" is the regatta's top ten, except in 14.5, where it is the race's.

### 14.1 The order to look at things

No published fixed method for tracks alone was found. This order is our own, built from the tests below.

1. Start, then first beat.
2. Speed and progress against boats on the same side of the wind in the same minute.
3. Is the difference speed or angle?
4. Turns: how many, and what each one costs.
5. Clean air.
6. The approach to each mark.
7. Which side paid, judged last.
8. Pick one or two things that repeat.

A track shows what happened, not why. It cannot show trim, heel, waves, what the crew saw or what they meant to do. The tool should find the moment and then ask.

### 14.2 What repeats, and what comes and goes

Each measure was split at random into two sets of races, 300 times, and the two halves compared across about 85 boats. 1 means a boat is the same every time; 0 means no pattern. The race's own middle was taken out first. "Link" is how closely it goes with finishing place (minus means more is better).

| Measure | Repeats, whole fleet | Repeats, top 40 | Link with finish, whole fleet |
|---|---:|---:|---:|
| Progress in the same wind, beats | 0.89 | 0.50 | -0.88 |
| Place at the first mark | 0.85 | 0.55 | 0.88 |
| Speed, beats | 0.75 | 0.68 | -0.54 |
| Speed, runs | 0.64 | 0.57 | -0.33 |
| Loss in each tack | 0.60 | 0.54 | 0.26 |
| Progress in the same wind, runs | 0.58 | 0.50 | -0.54 |
| Distance behind the gate boat | 0.49 | 0.19 | 0.36 |
| Tacks on the beats | 0.33 | 0.32 | 0.13 |
| Loss in each gybe | 0.15 | 0.10 | 0.08 |
| Loss at marks | 0.14 | 0.22 | 0.11 |
| Being on the side that paid | 0.04 | -0.03 | -0.12 |

- Progress on the beats and the first mark matter most. First-mark place fits published Olympic-class work: about 0.76 to 0.85 in the [Laser](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0322510) and 0.75 to 0.84 in the [RS:X](https://doi.org/10.3390/s26113312) (seen in search results, not read in full).
- Being on the paying side did not carry from race to race. So one race's side is not a habit. This does not say that choosing a side is luck: it is one regatta, and the paying side is only known afterwards.
- Gybe and mark losses are mostly noise in one race. Do not call them habits from one race.
- A link is not a cause. Finishing well and going well upwind are partly the same thing.

### 14.3 You against the top ten, same minute, same side

| | Speed | Angle | Progress | Races where you lost |
|---|---:|---:|---:|---:|
| Beats, 241 minutes | -0.05 kn | 1.1° lower | -0.7 BL a minute | 7 of 10 |
| Runs, 148 minutes | -0.07 kn | 2.3° less deep | -1.7 BL a minute | 7 of 10 |

- **Runs are an angle question first.** You were less deep in 9 of 10 races. In Races 2, 8 and 10 you were also slower.
- **Tacks:** each costs you about 1.0 BL against 1.2 for the top ten. You made about 11 a race and they made about 7. Four extra tacks cost only about 4 BL a race, and the number of tacks has little link with finishing place. So ask why, but do not call it a fault.
- Current and wind differences between boats are still in these numbers.

### 14.4 Clean air

Same boat, same race, against its own minutes with nobody within 20 BL to windward or leeward. Beats.

| Nearest boat | To windward | To leeward |
|---|---:|---:|
| 0 to 3 BL | -1.2 BL a minute | -0.5 |
| 3 to 6 BL | -1.1 | -0.4 |
| 6 to 10 BL | -0.5 | -0.1 |
| 10 to 15 BL | -0.3 | 0.0 |

- Even a boat to leeward goes with a small loss, so crowding itself costs something. **Best guess for bad air within 6 BL is about 0.7 BL a minute, not the full 1.1.***
- It fades out at about 10 to 15 BL. That is near the 8 to 10 lengths [Sailing World gives for light wind](https://www.sailingworld.com/how-to/speed-in-the-wind-shadow/). Our rule looks only 6 BL to windward and may be too short.
- You had a boat within 10 BL to windward 11% of the time on beats, the top ten 4%, and boats placed 11 to 40 9%. Most of the gap to the top ten comes from being further back, so this is not a habit on its own.
- Runs: a similar loss inside 6 BL, but few minutes, and boats to leeward lose too. Not settled.

### 14.5 The approach to the marks

Time from 20 BL short of the mark to rounding it, against the race's top ten, turned into BL.

| | Marks measured | Total lost | Typical | Likely range of the total |
|---|---:|---:|---:|---:|
| Windward marks | 18 | 66 BL | 1.8 BL | 30 to 107 |
| Leeward marks and gates | 19 | 19 BL | 1.4 BL | 3 to 34 |

- **The windward approach is where the easy lengths are.** Your usual loss on a beat would be about 11 BL over that stretch in total, not 66.
- It is not every time. Six approaches in Races 7 to 10 cost 62 of the 66 BL. In Races 1 to 6 there was little to win, and four approaches were among the five quickest in the fleet.
- Three of those six, 24 BL, were beats where you sailed past the layline (Race 7 both beats, Race 9 Beat 1). The rest, 38 BL, is not explained: Race 8 both beats and Race 10 Beat 1.
- Roundings themselves are level with the top ten: about 5.5 BL each for you, 5.2 to 6.5 for them.

### 14.6 Checked and left out

- **"First-beat progress matters ten times more than any other skill"** ([Sailing World](https://www.sailingworld.com/?p=76063), 49erFX). Left out. The next number in the article's own list is about a third as big, not a tenth, the measures are in different units, and it predicts race time, not place. It gives no number of races. It does agree in direction: start and first beat first.
- **"A tracker gives the outcome and not the cause"** ([Sailing World](https://www.sailingworld.com/?p=74377)). Fair, but it comes from someone selling video analysis.

### 14.7 What this suggests for the tool (not approved, not built)

1. End each night with one or two things to work on, chosen from what repeats.
2. Show the last 20 BL to each mark against the top ten.
3. Show clean air on beats, with an asterisk.
4. Compare with the ten nearest boats beside the top ten (N42).
5. Call something a habit only when it repeats across races.

## Appendix A — Complete reachable commit ledger

Date is the commit author date in UTC; shared ancestors are listed once. Subjects are historical labels, not proof of completeness. Click the SHA for the original commit and diff.

### Hayling VPP (55 unique commits)

| Date UTC | Commit | Subject | Reachable from |
|---|---|---|---|
| 2026-11-08 | [66f0e7d1](https://github.com/dhagan/hayling-vpp/commit/66f0e7d14644af15d6c8e074a7d8a40735616ef7) | Add 505 VPP research and tracking probe | main, handoff, viewer |
| 2026-11-08 | [ac6e46fd](https://github.com/dhagan/hayling-vpp/commit/ac6e46fd8f756f2482423bc08efb7e542b727793) | Add GPX track analysis toolkit | main, handoff, viewer |
| 2026-11-08 | [59872501](https://github.com/dhagan/hayling-vpp/commit/5987250194e0118478db7fc7d4f042f18929a5ae) | Add GoPro GPS telemetry extraction | main, handoff, viewer |
| 2026-11-08 | [78667d91](https://github.com/dhagan/hayling-vpp/commit/78667d9153b124f3b7348326733b99d2a6af4943) | Add GPS exports and VPP model work | main, handoff, viewer |
| 2026-11-08 | [f854f0b7](https://github.com/dhagan/hayling-vpp/commit/f854f0b736d29302b65af6af464f8cc4acded8e1) | Create chatgptsummary.md | main, handoff, viewer |
| 2026-11-08 | [4db4da54](https://github.com/dhagan/hayling-vpp/commit/4db4da54aa1e7b099c98efa9049d9e02a3192174) | Create chatgptwithequations.md | main, handoff, viewer |
| 2026-11-09 | [8723ed18](https://github.com/dhagan/hayling-vpp/commit/8723ed18e50669745855647d8971cf013a1e6c4a) | Document 505 VPP research workstreams | main, handoff, viewer |
| 2026-11-25 | [ddbc0ea8](https://github.com/dhagan/hayling-vpp/commit/ddbc0ea8f14db54e7232d047a2e0fbe8b5e144dc) | Add TracTrac race track investigation | main, handoff, viewer |
| 2026-11-25 | [f8a558e9](https://github.com/dhagan/hayling-vpp/commit/f8a558e9de12fcb26fc30f372f82dcc3c64ce96b) | Add verified TracTrac fleet export | main, handoff, viewer |
| 2026-11-25 | [50d58ca6](https://github.com/dhagan/hayling-vpp/commit/50d58ca6ed3badb4ecd09732fdae71e1a862fe43) | Add TracTrac analysis and local review viewer | main, handoff, viewer |
| 2026-11-25 | [936fa45d](https://github.com/dhagan/hayling-vpp/commit/936fa45d2d8f9c47cab30939be6eaaf3debeffb7) | Refactor GPS analysis and add viewer wind indicators | main, handoff, viewer |
| 2026-11-26 | [ee4ffca1](https://github.com/dhagan/hayling-vpp/commit/ee4ffca1eb09071bb4250eadaf9504540b00f4be) | Add world event exports and organize race data | main, handoff, viewer |
| 2026-12-03 | [fab5d701](https://github.com/dhagan/hayling-vpp/commit/fab5d7013617d3f40381a69e6021ff2962c2839f) | docs: add 505 GPS performance README.md | main, handoff, viewer |
| 2026-12-03 | [c283fb48](https://github.com/dhagan/hayling-vpp/commit/c283fb487c94ed2ff1126e7382f6280f3575563b) | docs: add 505 GPS performance modules.md | main, handoff, viewer |
| 2026-12-03 | [826cf3c7](https://github.com/dhagan/hayling-vpp/commit/826cf3c7ff44a14bd814065483ea4ad303f0502a) | docs: add 505 GPS performance interfaces.md | main, handoff, viewer |
| 2026-12-03 | [4e20a9bc](https://github.com/dhagan/hayling-vpp/commit/4e20a9bcf7f702264ed88dc2060b13eb1b529350) | docs: add 505 GPS performance performance-analysis.md | main, handoff, viewer |
| 2026-12-03 | [8c11ed45](https://github.com/dhagan/hayling-vpp/commit/8c11ed45a2233e915d288c9822c68ac14a210bfc) | docs: add 505 GPS performance decisions-and-roadmap.md | main, handoff, viewer |
| 2026-12-03 | [fc93a577](https://github.com/dhagan/hayling-vpp/commit/fc93a577c4ac38107348bb5e6cea43ec69037780) | docs: streamline README.md with five subsystems and VMC-first analysis | main, handoff, viewer |
| 2026-12-03 | [4206fdab](https://github.com/dhagan/hayling-vpp/commit/4206fdabe05d93935d0e5918c4ca036acef610b5) | docs: streamline modules.md with five subsystems and VMC-first analysis | main, handoff, viewer |
| 2026-12-03 | [d8279599](https://github.com/dhagan/hayling-vpp/commit/d827959934ad169aa79c3c310cb4311cba870f9e) | docs: streamline interfaces.md with five subsystems and VMC-first analysis | main, handoff, viewer |
| 2026-12-03 | [7266f399](https://github.com/dhagan/hayling-vpp/commit/7266f39952326ad7e399746b6d68dfe8e5925e6b) | docs: streamline performance-analysis.md with five subsystems and VMC-first analysis | main, handoff, viewer |
| 2026-12-03 | [5ba34d36](https://github.com/dhagan/hayling-vpp/commit/5ba34d36dcaba5a726aa1f79f1b82cd40a8f0f88) | docs: streamline decisions-and-roadmap.md with five subsystems and VMC-first analysis | main, handoff, viewer |
| 2026-12-03 | [9e605f9a](https://github.com/dhagan/hayling-vpp/commit/9e605f9ae80a03c1b6d574165428d6a1daa96d4c) | docs: add concrete post-race analysis questions and checkpoints | main, handoff, viewer |
| 2026-12-03 | [d58a0f45](https://github.com/dhagan/hayling-vpp/commit/d58a0f45cc78832503d4cdf252a209066f00b8b8) | docs: capture competitor feature research and Python reuse audit | main, handoff, viewer |
| 2026-12-03 | [df6fcde4](https://github.com/dhagan/hayling-vpp/commit/df6fcde4aeb0d39c946f1fa77550c168120d240e) | docs: link software landscape and Python reuse research | main, handoff, viewer |
| 2026-12-03 | [3983596f](https://github.com/dhagan/hayling-vpp/commit/3983596f2d5754ec20a868be8ec0fbceb0bfe329) | docs: add GitHub research on open-source sailing GPS analysis and reuse | main, handoff, viewer |
| 2026-12-03 | [57b77b62](https://github.com/dhagan/hayling-vpp/commit/57b77b629c72ba06d871a9014d68b02d2d9047c6) | docs: link GitHub research from brainstorm index | main, handoff, viewer |
| 2026-12-03 | [e8930e90](https://github.com/dhagan/hayling-vpp/commit/e8930e900bffb24d623ea3516e9e27030dbb3ff1) | docs: investigate source-level GitHub reuse, rank by verified code, correct SailGP notebook claim | main, handoff, viewer |
| 2026-12-03 | [f89a20c1](https://github.com/dhagan/hayling-vpp/commit/f89a20c1d30977610acd2d0247e40e14036dc393) | research: broaden GitHub discovery, inspect additional sailing analytics source, revise rankings | main, handoff, viewer |
| 2026-12-04 | [717cfa34](https://github.com/dhagan/hayling-vpp/commit/717cfa3461e4ed49d65408674ec3b04184c1aeb4) | Add TracTrac world event URLs | main, handoff, viewer |
| 2026-12-04 | [a49a0538](https://github.com/dhagan/hayling-vpp/commit/a49a05384e2aa3e7db3efcf9f68118e0509d4928) | Add post-race analysis workflow and diagnostics | main, handoff, viewer |
| 2026-12-04 | [51669d3a](https://github.com/dhagan/hayling-vpp/commit/51669d3a66a405a96a428854029501a4ec39109a) | Expand fleet and regatta post-race analysis | main, handoff, viewer |
| 2026-12-05 | [399e37d1](https://github.com/dhagan/hayling-vpp/commit/399e37d16a8568eef31796851b6abd4aa477a257) | Save race analysis and handoff | main, handoff, viewer |
| 2026-12-05 | [6d471902](https://github.com/dhagan/hayling-vpp/commit/6d471902fa8f9833edbc5eb577feca61e3d0d93f) | Focus race analysis on sailing questions | main, handoff, viewer |
| 2026-12-06 | [89725333](https://github.com/dhagan/hayling-vpp/commit/89725333acde536a30c61a544e1647e0d0d7b99e) | Add graph-first Race 1 analysis for USA 9252 | main, handoff, viewer |
| 2026-12-06 | [605b484d](https://github.com/dhagan/hayling-vpp/commit/605b484ddd51361d3dc7d1a2a54f7f950bc9a40d) | ]]]]]]]]]] | main, handoff, viewer |
| 2026-12-06 | [2bb4d063](https://github.com/dhagan/hayling-vpp/commit/2bb4d0636cbec3bc75687ae5ef2edbd60403defa) | Expand V2 race analysis and local MCP viewer | main, handoff, viewer |
| 2026-12-06 | [f51c14c5](https://github.com/dhagan/hayling-vpp/commit/f51c14c537ebd0b5f49a3a965540bc105fd498c4) | Add provisional fleet race index and comparisons | main, handoff, viewer |
| 2026-12-07 | [b7676757](https://github.com/dhagan/hayling-vpp/commit/b76767572660c2dcfd87883c82ab62054e18c8ea) | docs(plan): specify intra-leg fleet deltas and maneuver overlay design | main, handoff, viewer |
| 2026-12-07 | [dd70f52e](https://github.com/dhagan/hayling-vpp/commit/dd70f52e3bc7a1ba9e2ed90172dd7fdf267b859c) | Merge remote-tracking branch 'origin/main' | main, handoff, viewer |
| 2026-12-07 | [d0b80fb5](https://github.com/dhagan/hayling-vpp/commit/d0b80fb589f84e4e7cacb8dc4c59cc2319787f74) | Checkpoint race analysis V2 fleet and viewer work | main, handoff, viewer |
| 2026-12-07 | [a2d032ac](https://github.com/dhagan/hayling-vpp/commit/a2d032acd6324972ef3784f848b60027a4a64fe8) | Analyze Race V2: fleet viewer, race parts, generic modules | main, viewer |
| 2026-12-07 | [4df47f78](https://github.com/dhagan/hayling-vpp/commit/4df47f78e072c32375434ffb61c9afa3978dd20d) | Analyze Race V2: rabbit gate starts, course sides, start timing, lifts/headers | main, viewer |
| 2026-12-07 | [694fb1b9](https://github.com/dhagan/hayling-vpp/commit/694fb1b9be08e4caf4bdef00314a6d5bfe990409) | Add equal-progress time gaps, gate-midpoint targets, maneuver loss, full polar | main, viewer |
| 2026-12-08 | [2d147262](https://github.com/dhagan/hayling-vpp/commit/2d147262c521b3d5033c025b6cb936b7159cbbb9) | Gate starts from the pathfinder launch; maneuver recovery; fleet tack wind | main, viewer |
| 2026-12-08 | [d97039cf](https://github.com/dhagan/hayling-vpp/commit/d97039cfa0dc18459384a81824ed5f949a6c6d61) | Clearer names and organized data folders | main, viewer |
| 2026-12-08 | [38d89d7f](https://github.com/dhagan/hayling-vpp/commit/38d89d7f2a3ee82d229c8fdc30614a30fadd1400) | Fleet target polars, fleet wind direction, VMC for all boats, gate starts everywhere | main, viewer |
| 2026-12-08 | [0d64024b](https://github.com/dhagan/hayling-vpp/commit/0d64024b669a17b6375cb40521fc64d6262fcb6b) | v1.1: fitted target polars, tidal current, wind and current fields in graphs | main, viewer |
| 2026-12-09 | [8996648b](https://github.com/dhagan/hayling-vpp/commit/8996648bdbfdd7c4bff01600fdd2206cce8c28ef) | v1.1: handoff update (committed, tagged, experiment files removed) | main, viewer |
| 2026-12-09 | [5c53effb](https://github.com/dhagan/hayling-vpp/commit/5c53effb815e550235457f315b59f0edcdc0a73f) | v1.1: show version, commit and start time in the viewer header | main, viewer |
| 2026-12-23 | [c89b5b79](https://github.com/dhagan/hayling-vpp/commit/c89b5b79bce7c074c20bc7121516f777dee770f2) | Save 505 Optimization research session handoff | handoff |
| 2026-12-23 | [0800df07](https://github.com/dhagan/hayling-vpp/commit/0800df072a57e62d807f54ab5c8ca4c64bb914e3) | Checkpoint expanded 505 coaching research requirements | handoff |
| 2026-12-23 | [899cf791](https://github.com/dhagan/hayling-vpp/commit/899cf791dd2974fa36c514491f3e738dc3a75549) | Record verified race analysis code search findings | handoff |
| 2026-12-23 | [644d139f](https://github.com/dhagan/hayling-vpp/commit/644d139f9a32f09bc628715b8db6a1ede84cfdf4) | Capture grilling decisions and next architecture review tasks | handoff |
| 2026-12-24 | [045bb1ce](https://github.com/dhagan/hayling-vpp/commit/045bb1ce166512aa79f2e6244778df583aecccc0) | Merge PR #3: v1.1 fleet viewer, wind, and tidal-current data | main |

### 505-analysis (4 commits)

| Date UTC | Commit | Subject |
|---|---|---|
| 2026-11-25 | [f8f4a213](https://github.com/dhagan/505-analysis/commit/f8f4a2136a5607795198f81dbdd7fcb04c09c873) | Add plan directory |
| 2026-11-26 | [f43fcc56](https://github.com/dhagan/505-analysis/commit/f43fcc5695e709eb96ae38412b3718c8bd309f4d) | Add top-20 GPS analysis workflow and handoff |
| 2026-11-26 | [625d715d](https://github.com/dhagan/505-analysis/commit/625d715dff3465be0c4eba7e9037bc483039b8bb) | Add first-beat review and variation analysis |
| 2026-11-26 | [bbf90beb](https://github.com/dhagan/505-analysis/commit/bbf90beb54682315b9a65611df92e15a3ab3cfe4) | Handle replayed TracTrac segments in first-beat review |

## Appendix B — Research/document evidence index

The links below pin the branch snapshot examined. Identical blob versions shared across branches are listed once; differing versions are separate rows. The retrieved set includes 96 distinct Hayling Markdown versions, four 505-analysis Markdown files, additional source code/data references, and four Library documents. Not every generated sample report or historical source file was individually read end to end; relevant source documents, their findings and version histories are prioritized. No new external website or paper read is claimed from this index.

| Hayling path (pinned) | Branch examined | Blob prefix |
|---|---|---|
| [505_VPP_Research_History_and_Report.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/505_VPP_Research_History_and_Report.md) | main | `7c5d193a` |
| [analyze-race-v2/docs/copilot brainstorm/decisions-and-roadmap.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/copilot%20brainstorm/decisions-and-roadmap.md) | main | `c60588ed` |
| [analyze-race-v2/docs/copilot brainstorm/GitHub research.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/copilot%20brainstorm/GitHub%20research.md) | main | `13b03903` |
| [analyze-race-v2/docs/copilot brainstorm/interfaces.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/copilot%20brainstorm/interfaces.md) | main | `c31109aa` |
| [analyze-race-v2/docs/copilot brainstorm/modules.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/copilot%20brainstorm/modules.md) | main | `50a1656e` |
| [analyze-race-v2/docs/copilot brainstorm/performance-analysis.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/copilot%20brainstorm/performance-analysis.md) | main | `0936c6e8` |
| [analyze-race-v2/docs/copilot brainstorm/post-race-analysis.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/copilot%20brainstorm/post-race-analysis.md) | main | `969c2019` |
| [analyze-race-v2/docs/copilot brainstorm/README.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/copilot%20brainstorm/README.md) | main | `eec5e4db` |
| [analyze-race-v2/docs/copilot brainstorm/software-landscape-and-python-reuse.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/copilot%20brainstorm/software-landscape-and-python-reuse.md) | main | `a6d0b517` |
| [analyze-race-v2/docs/fleet-comparison-proposal.md](https://github.com/dhagan/hayling-vpp/blob/644d139f9a32f09bc628715b8db6a1ede84cfdf4/analyze-race-v2/docs/fleet-comparison-proposal.md) | handoff | `bf1832a5` |
| [analyze-race-v2/docs/fleet-comparison-proposal.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/fleet-comparison-proposal.md) | main | `45b31ff8` |
| [analyze-race-v2/docs/graph-change-v1.1.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/graph-change-v1.1.md) | main | `977b1a4f` |
| [analyze-race-v2/docs/graph-schema.md](https://github.com/dhagan/hayling-vpp/blob/644d139f9a32f09bc628715b8db6a1ede84cfdf4/analyze-race-v2/docs/graph-schema.md) | handoff | `4c659c92` |
| [analyze-race-v2/docs/graph-schema.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/graph-schema.md) | main | `cf290473` |
| [analyze-race-v2/docs/handoff.md](https://github.com/dhagan/hayling-vpp/blob/644d139f9a32f09bc628715b8db6a1ede84cfdf4/analyze-race-v2/docs/handoff.md) | handoff | `167219a0` |
| [analyze-race-v2/docs/handoff.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/handoff.md) | main | `ba2abf23` |
| [analyze-race-v2/docs/plan.md](https://github.com/dhagan/hayling-vpp/blob/644d139f9a32f09bc628715b8db6a1ede84cfdf4/analyze-race-v2/docs/plan.md) | handoff | `e0b9a73c` |
| [analyze-race-v2/docs/plan.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/plan.md) | main | `bbdc4a84` |
| [analyze-race-v2/docs/reuse-audit.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/reuse-audit.md) | main | `3f2649f7` |
| [analyze-race-v2/docs/target-card.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/target-card.md) | main | `e3381906` |
| [analyze-race-v2/HANDOFF.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/HANDOFF.md) | main | `3ca425fd` |
| [analyze-race-v2/mcp-server/README.md](https://github.com/dhagan/hayling-vpp/blob/644d139f9a32f09bc628715b8db6a1ede84cfdf4/analyze-race-v2/mcp-server/README.md) | handoff | `c477b0c6` |
| [analyze-race-v2/mcp-server/README.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/mcp-server/README.md) | main | `90e346ed` |
| [analyze-race-v2/plan/current-in-graphs-plan.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/plan/current-in-graphs-plan.md) | main | `05b1e367` |
| [analyze-race-v2/plan/data-schemas-design-report.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/plan/data-schemas-design-report.md) | main | `5226f1ff` |
| [analyze-race-v2/plan/fleet-comparison.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/plan/fleet-comparison.md) | main | `4191e23f` |
| [analyze-race-v2/plan/handoff-2026-12-08.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/plan/handoff-2026-12-08.md) | main | `37c80483` |
| [analyze-race-v2/plan/handoff-analysis.md](https://github.com/dhagan/hayling-vpp/blob/644d139f9a32f09bc628715b8db6a1ede84cfdf4/analyze-race-v2/plan/handoff-analysis.md) | handoff | `2e799d52` |
| [analyze-race-v2/plan/handoff-analysis.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/plan/handoff-analysis.md) | main | `f306c0fc` |
| [analyze-race-v2/plan/implementation.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/plan/implementation.md) | main | `03846adb` |
| [analyze-race-v2/plan/intra-leg-fleet-delta-design.md](https://github.com/dhagan/hayling-vpp/blob/644d139f9a32f09bc628715b8db6a1ede84cfdf4/analyze-race-v2/plan/intra-leg-fleet-delta-design.md) | handoff | `8f7aaafe` |
| [analyze-race-v2/plan/intra-leg-fleet-delta-design.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/plan/intra-leg-fleet-delta-design.md) | main | `7b467e05` |
| [analyze-race-v2/plan/metrics.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/plan/metrics.md) | main | `3c812d6b` |
| [analyze-race-v2/plan/pathfinder-gate-start-plan.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/plan/pathfinder-gate-start-plan.md) | main | `08dbcb9c` |
| [analyze-race-v2/plan/pathfinders.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/plan/pathfinders.md) | main | `cdedd497` |
| [analyze-race-v2/plan/polar-notes.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/plan/polar-notes.md) | main | `bbdc1f66` |
| [analyze-race-v2/plan/requirements.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/plan/requirements.md) | main | `069aa475` |
| [analyze-race-v2/viewer/README.md](https://github.com/dhagan/hayling-vpp/blob/644d139f9a32f09bc628715b8db6a1ede84cfdf4/analyze-race-v2/viewer/README.md) | handoff | `043bbe1f` |
| [analyze-race-v2/viewer/README.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/viewer/README.md) | main | `ac5ffd9b` |
| [chatgptsummary.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/chatgptsummary.md) | main | `54d40518` |
| [chatgptwithequations.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/chatgptwithequations.md) | main | `3c8239e7` |
| [copilot brainstorm/decisions-and-roadmap.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/copilot%20brainstorm/decisions-and-roadmap.md) | main | `6fc76990` |
| [copilot brainstorm/GitHub research.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/copilot%20brainstorm/GitHub%20research.md) | main | `868048ef` |
| [copilot brainstorm/interfaces.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/copilot%20brainstorm/interfaces.md) | main | `975e0611` |
| [copilot brainstorm/modules.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/copilot%20brainstorm/modules.md) | main | `27b4b28e` |
| [copilot brainstorm/performance-analysis.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/copilot%20brainstorm/performance-analysis.md) | main | `a9814770` |
| [copilot brainstorm/post-race-analysis.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/copilot%20brainstorm/post-race-analysis.md) | main | `0e090e66` |
| [copilot brainstorm/README.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/copilot%20brainstorm/README.md) | main | `03b3202d` |
| [copilot brainstorm/software-landscape-and-python-reuse.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/copilot%20brainstorm/software-landscape-and-python-reuse.md) | main | `8f18d12f` |
| [plan/505-optimization-handoff.md](https://github.com/dhagan/hayling-vpp/blob/644d139f9a32f09bc628715b8db6a1ede84cfdf4/plan/505-optimization-handoff.md) | handoff | `1ff8afe0` |
| [plan/handoff.vpp-from-gps.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/plan/handoff.vpp-from-gps.md) | main | `3c982acb` |
| [POLAR_GENERATION_PLAN.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/POLAR_GENERATION_PLAN.md) | main | `c18a9327` |
| [race-analysis-tractrac/docs/copilot brainstorm/decisions-and-roadmap.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/copilot%20brainstorm/decisions-and-roadmap.md) | main | `d1501420` |
| [race-analysis-tractrac/docs/copilot brainstorm/interfaces.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/copilot%20brainstorm/interfaces.md) | main | `3d2e440c` |
| [race-analysis-tractrac/docs/copilot brainstorm/modules.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/copilot%20brainstorm/modules.md) | main | `fb6b54b0` |
| [race-analysis-tractrac/docs/copilot brainstorm/performance-analysis.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/copilot%20brainstorm/performance-analysis.md) | main | `33a3d4b4` |
| [race-analysis-tractrac/docs/copilot brainstorm/post-race-analysis.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/copilot%20brainstorm/post-race-analysis.md) | main | `2b597476` |
| [race-analysis-tractrac/docs/copilot brainstorm/README.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/copilot%20brainstorm/README.md) | main | `fb8221be` |
| [race-analysis-tractrac/docs/handoff.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/handoff.md) | main | `cf2a83b8` |
| [race-analysis-tractrac/docs/optimal-track/README.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/optimal-track/README.md) | main | `616bbeda` |
| [race-analysis-tractrac/docs/post-race-algorithm-reference.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/post-race-algorithm-reference.md) | main | `659db26e` |
| [race-analysis-tractrac/docs/post-race-architecture-reference.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/post-race-architecture-reference.md) | main | `2688e985` |
| [race-analysis-tractrac/docs/post-race-capability-register.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/post-race-capability-register.md) | main | `75a610c3` |
| [race-analysis-tractrac/docs/post-race-docs-index.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/post-race-docs-index.md) | main | `973714f7` |
| [race-analysis-tractrac/docs/post-race-flow.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/post-race-flow.md) | main | `a6c8b525` |
| [race-analysis-tractrac/docs/post-race-operator-guide.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/post-race-operator-guide.md) | main | `36b95758` |
| [race-analysis-tractrac/docs/post-race-question-evidence-map.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/post-race-question-evidence-map.md) | main | `bb5a728e` |
| [race-analysis-tractrac/docs/post-race-question-matrix.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/post-race-question-matrix.md) | main | `ee93c7fd` |
| [race-analysis-tractrac/docs/post-race-start-analysis.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/post-race-start-analysis.md) | main | `582f8c00` |
| [race-analysis-tractrac/docs/race1-course-leg-metrics-provisional.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/race1-course-leg-metrics-provisional.md) | main | `6eaa8f33` |
| [race-analysis-tractrac/docs/README.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/README.md) | main | `e1afe709` |
| [race-analysis-tractrac/docs/software-requirements.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/race-analysis-tractrac/docs/software-requirements.md) | main | `18f74091` |
| [tractrac/handoff.tractrac.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/tractrac/handoff.tractrac.md) | main | `63e210e4` |
| [tractrac/RACE_DATA_INVESTIGATION.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/tractrac/RACE_DATA_INVESTIGATION.md) | main | `af2b5deb` |
| [tractrac/README.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/tractrac/README.md) | main | `f502b582` |
| [tractrac/tractrac-world-urls.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/tractrac/tractrac-world-urls.md) | main | `9c0e32a2` |
| [vpp-from-470-49er/DOWNLOADS.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-from-470-49er/DOWNLOADS.md) | main | `52814177` |
| [vpp-from-470-49er/README.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-from-470-49er/README.md) | main | `27355e6a` |
| [vpp-from-470-49er/STATUS_SUMMARY.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-from-470-49er/STATUS_SUMMARY.md) | main | `d2de46a9` |
| [vpp-from-470-49er/TRANSFER_METHOD.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-from-470-49er/TRANSFER_METHOD.md) | main | `6dc86059` |
| [vpp-from-470-49er/WORK_LOG.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-from-470-49er/WORK_LOG.md) | main | `d65635c1` |
| [vpp-from-gopro/README.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-from-gopro/README.md) | main | `70fa6e26` |
| [vpp-from-gopro/STATUS_SUMMARY.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-from-gopro/STATUS_SUMMARY.md) | main | `7a5baa8b` |
| [vpp-from-gopro/TELEMETRY_FINDINGS.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-from-gopro/TELEMETRY_FINDINGS.md) | main | `4c89480a` |
| [vpp-from-gopro/WORK_LOG.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-from-gopro/WORK_LOG.md) | main | `fca32e88` |
| [vpp-from-gpx/ASSESSMENT.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-from-gpx/ASSESSMENT.md) | main | `2f991a0d` |
| [vpp-from-gpx/README.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-from-gpx/README.md) | main | `a0fa955a` |
| [vpp-from-gpx/STATUS_SUMMARY.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-from-gpx/STATUS_SUMMARY.md) | main | `8efdf51c` |
| [vpp-from-gpx/WORK_LOG.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-from-gpx/WORK_LOG.md) | main | `5949b3f3` |
| [vpp-from-tractrac/README.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-from-tractrac/README.md) | main | `be0a5e56` |
| [vpp-from-tractrac/viewer/README.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-from-tractrac/viewer/README.md) | main | `44108967` |
| [vpp-polar-options-and-plan.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-polar-options-and-plan.md) | main | `aa6d63a3` |
| [vpp-theoretical/README.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-theoretical/README.md) | main | `74e3e38a` |
| [vpp-theoretical/SOURCES.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-theoretical/SOURCES.md) | main | `7063ec12` |
| [vpp-theoretical/STATUS_SUMMARY.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-theoretical/STATUS_SUMMARY.md) | main | `8479fe4a` |
| [vpp-theoretical/WORK_LOG.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-theoretical/WORK_LOG.md) | main | `6e371657` |

### 505-analysis document versions

| Path | Blob prefix |
|---|---|
| [plan/handoff.tractrac-top20-polar.md](https://github.com/dhagan/505-analysis/blob/bbf90beb54682315b9a65611df92e15a3ab3cfe4/plan/handoff.tractrac-top20-polar.md) | `cead3d44` |
| [plan/tractrac-top20-polar-cheatsheet.md](https://github.com/dhagan/505-analysis/blob/bbf90beb54682315b9a65611df92e15a3ab3cfe4/plan/tractrac-top20-polar-cheatsheet.md) | `c79256b7` |
| [plan/tractrac-top20-polar-plan.md](https://github.com/dhagan/505-analysis/blob/bbf90beb54682315b9a65611df92e15a3ab3cfe4/plan/tractrac-top20-polar-plan.md) | `b3599699` |
| [vpp-from-gps/README.md](https://github.com/dhagan/505-analysis/blob/bbf90beb54682315b9a65611df92e15a3ab3cfe4/vpp-from-gps/README.md) | `3034b2ca` |

## Appendix C — External source catalogue links

For exact URL-level provenance, access dates, code functions, download SHA-256, and the status of individual leads, use these preserved source ledgers rather than relying on this condensed narrative. The URLs are historically recorded, not freshly link-tested.

- [505_VPP_Research_History_and_Report.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/505_VPP_Research_History_and_Report.md)
- [vpp-theoretical/SOURCES.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-theoretical/SOURCES.md)
- [vpp-from-470-49er/DOWNLOADS.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-from-470-49er/DOWNLOADS.md)
- [vpp-from-gopro/TELEMETRY_FINDINGS.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-from-gopro/TELEMETRY_FINDINGS.md)
- [vpp-polar-options-and-plan.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/vpp-polar-options-and-plan.md)
- [tractrac/RACE_DATA_INVESTIGATION.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/tractrac/RACE_DATA_INVESTIGATION.md)
- [tractrac/tractrac-world-urls.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/tractrac/tractrac-world-urls.md)
- [analyze-race-v2/docs/copilot brainstorm/software-landscape-and-python-reuse.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/copilot%20brainstorm/software-landscape-and-python-reuse.md)
- [analyze-race-v2/docs/copilot brainstorm/GitHub research.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/copilot%20brainstorm/GitHub%20research.md)
- [analyze-race-v2/docs/reuse-audit.md](https://github.com/dhagan/hayling-vpp/blob/045bb1ce166512aa79f2e6244778df583aecccc0/analyze-race-v2/docs/reuse-audit.md)

**Update discipline:** append recovered interviews, newly verified source citations, actual test results and decisions with dates and immutable repository refs. Do not rewrite an old hypothesis into a historical fact. Keep research.md distinct from current requirements, specification, implementation and tasks.
