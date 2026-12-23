# Competitive product review — initial evidence, 2026-12-23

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
