# T20a - Sailor results page scaffold

Status: **implemented and checked on real Race 1 data; not reviewed by the owner.** Covers the shared-selection part of R01 and the GPS-only part of R09. It does not complete T20b or T20c.

## What it does

`coach/results.py` writes one private, self-contained HTML page from the fleet inventory, cohorts and leg event graph. It adds no analysis.

- One selection (boat, part of the race, comparison boat, time interval, cursor) lives in `coach/web/results-model.js`. Every view reads it, and nothing else holds a time.
- A leg uses that boat's own boundary times. A start, mark or finish uses 30 s either side of its time (display margin only), with the cursor on it. Changing boat keeps the same leg or mark.
- An unresolved boundary, or a boat without a track, gives **no** interval and a reason in every view. The previous interval is never kept.
- Whole race runs from start to finish. If either is unresolved, or the finish is isolated, it becomes "Whole recording" and says why.
- Overview, Legs, and Track and speed are live. Track and speed uses the T08 `replay-model.js` unchanged.
- Maneuvers (T10b), Gaps (T13a), Wind and current (T11b, T11c, T11d), Polar (T12a) and Debrief (T14a) say they are unavailable and name the task. They show no analysis figures.
- Boundaries are labelled candidate, provisional start, ambiguous, isolated or unresolved, and the page calls them unreviewed, as the graph does.
- Default boats are the subject plus every member of both published cohorts, including those without a track. `--boat` adds others.

The generator stops if the graph and cohorts name a different inventory, a source track differs, a boundary time falls outside its source fixes, an unresolved boundary has no reason, or legs disagree with their boundaries. It refuses output under `docs/` (any letter case) and never overwrites. The page's content policy blocks network requests.

## Reproduce privately

```sh
python -m coach.cohorts data/reference/hayling-2026-results.csv .private/fleet_inventory.json \
  --aliases data/reference/hayling-2026-race1-reviewed-aliases.csv \
  --results-source <scoring-table-url> --results-as-of 2026-07-11 --results-status provisional > .private/cohorts.json
python -m coach.results .private/fleet_inventory.json <race1-fleet> .private/cohorts.json .private/legs.json .private/results.html
python -m unittest discover -s tests
```

## Checked on 2026-12-24

**Automated.** Full suite: 76 tests, OK, 1 skipped (PyArrow not installed). Six are new; one of them runs 10 JavaScript tests of the selection model.

**Real data.** Subject USA 9252, 20 default boats plus GBR 8793, USA 9179, GBR 9236 and GBR 8881 to exercise isolated and unresolved cases: 24 boats, 41,028 fixes, one boat without a track (GER 9260), 2.3 MB page.

**Browser** (desktop app's built-in Chromium browser):

| Check | Result |
|---|---|
| 1280 px and 375 px wide | Readable; no sideways page scroll |
| 8 views x 24 boats x 7 parts of the race, at 375 px (1,344 combinations) | Selectors, highlighted row, unavailable-view text and track visibility agreed with the shared state every time |
| Keyboard | Tab and Enter selected Mark 1A and kept focus; arrow keys moved time by 1 s |
| Playback, and clicking the speed chart | Moved the shared cursor; changing leg stopped playback |
| Console | No messages on the final build |

The first build logged one console error, the page's content policy blocking its own empty icon. That was fixed before the checks on the final build. The 1,344-combination sweep ran on the build just before the final one; the only later change was to stop counting isolated passages as found.

The dark colours were viewed once on Track and speed by forcing them on, because this browser always shows local files in light mode.

## Remaining

- Not tested: a real phone, other browsers, or a screen reader. No browser check runs in CI.
- Boundaries have no boundary-by-boundary review; the start remains the provisional T09 estimate.
- T20b: standings, a cohort reference, evidence and event links for the new analyses, and connecting the unavailable views as their tasks finish. Their data formats are not defined here.
- The comparison boat is shown at the same clock time, not the same place on the course. That needs T13a.
- Times are UTC. Local time is not shown because the inputs do not state a time zone.
- The page holds real positions. Keep it out of `docs/`, commits and public hosting.
