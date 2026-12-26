# T08 — private synchronized GPS replay

The replay is an inspectable vertical slice for R01 and R09, not a course or event analysis. A single UTC integer-microsecond cursor and interval drive the track canvas, ground-speed canvas and evidence table. Replay is generated locally from the integrity-verified inventory and versioned cohort selection. It checks inventory and cohort hashes and track endpoint lineage. The default selection is the configured subject plus the first eligible member of each distinct overall/race cohort (deduplicated), plus the optional configured individual reference; `--boat` can replace the automatic peer selection. A missing selected track remains visible as missing, not replaced. No aggregate cohort statistic is implied by displaying the sample peers.

## Reproduce privately

```sh
python -m coach.replay .private/fleet_inventory.json .private/fleet \
  .private/cohorts_approved.json .private/replay.html
# Open the resulting local file in a browser; it is self-contained.
# Additional published sail identities may be passed with repeated --boat.
python -m unittest discover -s tests -v
node --test tests/test_replay_model.js
# Optional Playwright installed with Chromium:
PYTHONPATH=. python tests/replay_browser_check.py --private-html .private/replay.html
```

Private output is created exclusively with mode 0600, outside docs/. Do not commit it, share screenshots of private tracks, upload GPS data, or deploy it. The generated HTML is static, with no network calls or external dependencies; the public-safe architecture dashboard remains separate.

## Rules

- Speed is an interval-average **ground** speed, converted from m/s to knots only for display, not a water speed or an instantaneous fix speed. Each supported edge is half-open [start, end); the last fix has no following speed.
- Exact valid fixes are observed; positions strictly inside a supported edge are linearly interpolated and explicitly estimated. Ambiguous fixes, gaps, and outside-coverage intervals do not produce estimated positions or speed. No smoothing or gap bridging; map uses a local equirectangular projection sufficient for this limited venue, not navigation.
- Interval selection clips supported track and speed segments consistently; playback, slider and speed-plot selection update the same cursor. Evidence gives source SHA-256, position and speed-edge ordinals, position and speed status. The `replay.selectInterval(start_us,end_us)` contract is ready for later **reviewed** events. No legs, gates, marks or maneuvers are yet inferred.
- Playback rate, visible boats and interval are configurable; selection defaults use the T06 configuration. A generated replay contains only the selected boats.
- GPS-only support is implemented; missing heading, wind, water speed or heading sensors do not block supported ground-speed playback.

## Validation

Real integrity-verified Race 1 input produced three distinct selected tracks, 5,362 fixes, 5,356 supported edges and 3 unsupported edges. JavaScript checked every exact fix and every supported/unsupported edge midpoint for expected support, no interpolation across gaps, and speed parity. Aggregate [validation record](replay-validation.json) includes the input and private-output hashes. 29 Python tests (including Node wrapper) and four JavaScript subtests passed locally. A local Playwright run was blocked by a missing Chromium executable; the committed synthetic browser workflow runs independent of private GPS and checks seeking, interval validation, boat toggles, playback, evidence linkage and mobile layout. Synthetic browser verification passed (see CI verification below). Code/workflow checkpoint `1227f74`. T08 implementation and real-data model verified; real data was verified in the shared JS model rather than a real-data browser session; downstream reviewed-event linkage remains open. No change to main or deployment.


**CI verification:** [regression run 51494887638](https://github.com/dhagan/505-coach/actions/runs/51494887638) checked out exact `1227f74702ce31a3896dbfd09623d68b8f244671`; 29 tests in 1.922 s, OK, including the Node wrapper. [Browser run 51494887782](https://github.com/dhagan/505-coach/actions/runs/51494887782), same SHA, passed synthetic Chromium interactive controls and mobile-width checks with zero page errors. Real-data JS model and synthetic browser checks are separate; no local real-data browser run was completed. T08 GPS replay vertical slice complete; reviewed-event linkage is downstream. T09 next. T07 remains partial; no main merge or deployment.
