# Analysis gap review - 2026-12-24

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
