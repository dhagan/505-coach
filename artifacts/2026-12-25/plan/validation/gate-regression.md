# T09 — guard boat, tracked limit passage, and moving-gate crossing

## Source roles and rule evidence

- The original immutable course source is `dhagan/hayling-vpp` commit `dd70f52e3bc7a1ba9e2ed90172dd7fdf267b859c`; each race course file supplies a viewer-derived **UNOFFICIAL** signal and mark observations. The `Start` map item contains `Committee Vessel` and `PIN` targets. The owner identified the moving `PIN` as the guard boat and clarified that the opening occurs when it passes the limit mark. The observed geometry strongly supports using the first tracked Start endpoint (`Committee Vessel`) as the provisional leeward-limit track. Its tracker label is not proof of the legal mark identity or the location of the gate-vessel stern.
- The [class standard sailing instructions](https://int505.org/about-the-505/resources-for-organisers/standard-sailing-instructions/) explain the first-race committee appointment, subsequent prior-race finish rank (10th, next eligible when needed; class template also has a small-fleet rule), and start-line endpoint roles. The [2026 notice of race](https://sailevent.net/viewdoc.ashx?m=n&v=432#page=3) refers to the [event notice board](https://sailevent.net/noticeboard/1bb) for event sailing instructions; the actual event SI and official pathfinder nomination were not retrieved. The [class Day 1 report](https://int505.org/blog/2026/07/07/day-1-report/) gives an approximate first-race start. Treat actual assignments, official signal and gate closure as unverified. No scoring/OCS decisions are made.
- Earlier 505 Coach T09 initial experiment used a guard-position anchor at an assumed opening time. It has been superseded by the owner clarification: the line runs from the time-matched tracked limit point to the guard. The exact observed passage defines the **geometric** opening candidate. Neither endpoint is replaced with an extrapolated track.

## Method and configuration

`config/gate-defaults.json` controls mark roles, search windows, supported gap durations, proximity and departure thresholds, guard/rabbit matching, slow and return phase thresholds, endpoint margin, and alternate opening offsets. The primary mode is tracked limit passage; the viewer-offset mode is an explicit sensitivity analysis, not an implicit substitution. Missing signal support produces no candidate. Near-identical duplicated route occurrences of one mark are accepted only if identical; conflicting duplicate names are rejected.

1. Interpolate only on supported mark and competitor edges (original source ordinals and immutable source IDs). Partition at every endpoint knot. Minimize squared guard/limit separation along each piecewise-linear interval; require a local minimum, supported outward separation over 30 s, proximity within 20 m and no equally close separate passage. Do not regard arbitrary outward motion as a start.
2. Race 1 candidate pathfinder: compare every boat to the observed guard track on the same UTC samples. A sole qualifying near-guard boat is a strong hypothesis, not an official nomination.
3. Compute boat/guard/limit coordinates in a local metre frame. The signed area between moving line and competitor is quadratic within a joint linear interval. Solve all courseward roots; require a finite segment away from endpoints, a supported starboard-side **ground-course** proxy, and a genuine sign change across the crossing. No bridging gaps, no tack/OCS assertion. Keep each candidate and original supporting boat/guard/limit ordinals.
4. Detect slow/return phases from observed guard movement. The return phase bounds useful proxy geometry; it is not a verified official close signal.

## Ten-race gate-opening regression (actual course observations)

The identical code ran on all ten archived viewer course files. Nine valid signal timestamps produced unique supported limit passages; Race 6 has a contradictory metadata date and is not silently corrected. Running the same passage geometry as an explicitly separate first-15-minute tracking-window recovery yields a candidate there too.

| Race | Geometric opening (UTC) | Relative to viewer signal (s) | Guard/limit separation (m) |
|---|---|---:|---:|
| 1 | July 6 12:12:02 | -57.84 | 2.78 |
| 2 | July 6 13:47:08 | +7.56 | 7.44 |
| 3 | July 7 12:00:04 | +4.48 | 4.30 |
| 4 | July 7 13:35:05 | +4.94 | 4.58 |
| 5 | July 8 12:51:07 | +6.59 | 4.85 |
| 6 | July 8 14:23:02 (recovery only) | invalid source date | 3.70 |
| 7 | July 10 12:12:04 | +4.38 | 3.34 |
| 8 | July 10 14:03:58 | -1.78 | 1.73 |
| 9 | July 11 11:29:03 | +2.63 | 2.87 |
| 10 | July 11 13:09:59 | -1.05 | 0.66 |

All ten display consistent guard/limit passage behavior, with separation smaller than 8 m. Race 1's source timestamp is almost a minute after the geometric opening; eight of the nine valid-date races are within 8 s of theirs. Race 6 recovery is a geometric candidate, not official correction. [Ten-race provenance and evidence](gate-ten-race-regression.json). This is the **mark-role/opening regression** on all ten races, not yet full-fleet crossing validation across all ten.

## Race 1 fleet evidence

- AUS 9278 alone qualifies as pathfinder candidate: 61 synchronized samples, 100% within 20 m, median separation 7.26 m, max 9.33 m; next candidate median separation 201.91 m. The guard/limit roles and candidate require official/owner review.
- Tracked-limit opening 12:12:02.164 UTC. 83/91 unique geometric crossings, two multiple candidates, five no candidate (including three empty tracks), one candidate pathfinder excluded. Missing crossings do not mean DNS. No extrapolation.
- USA 9252: supported candidate at approx 12:12:42 UTC, **40.17 s after geometric opening**; distance along estimated moving gate 120.72 m of 125.32 m. The data indicate ~4.6 m behind the tracked endpoint, not legal clearance. Compare sensitivity scenarios and exact source ordinals in [Race 1 evidence](race1-gate-validation.json). Estimated crossing is stable in time over the tested opening window because both endpoints are observed; the official start and actual guard/launch offset are still unverified.

## Reproduce privately

Obtain the exact authorized course JSON and original fleet sources from the pinned private repository; source Git blob SHAs appear in the evidence. Do not publish or commit the track-bearing windows. Example:

```sh
python -m coach.course_context .private/course-r1-original.json .private/course-window.json
# For R2–10 supply --race N --blob <from ten-race evidence>.
# For explicit R6 recovery also supply --anchor tracking_start --before 0 --after 1080.
python -m coach.gate .private/fleet_inventory.json .private/fleet .private/course-window.json .private/gate-analysis.json
python -m coach.gate_regression .private/course-window.json .private/course-window-r{2,3,4,5,6,7,8,9,10}.json --recovery-window .private/course-window-r6-recovery.json
python -m unittest discover -s tests -v
```

Code checkpoint `0b07d53`; 42 local tests passed (13 new gate cases including exact root, rotating gate, moving limit, gaps, wrong direction, touch vs crossing, source hash/ordinals, date conflict, guard match, rule, slow phase and configured settings). Evidence checkpoint `72c1c6c`; CI passed (see exact verification below). T09 geometry substantially validated with ten-race mark regression; full official rule/nomination/closure and reviewed crossings remain pending, T10 can now use explicit provisional opening/track geometry but must not treat it as official. Main unchanged; no deployment.


**CI verification:** [GitHub Actions 51588507824](https://github.com/dhagan/505-coach/actions/runs/51588507824) checked out exact `72c1c6cbcbea6ee64b286d4f8d6f50c8b8383a9f`; all 42 tests in 0.989 s, OK. The ten-race real-data mark-opening regression was separately run privately; CI used synthetic fixtures, not raw fleet inputs. T09 official/reviewed role and start verification plus wider fleet crossing regression remain open.
