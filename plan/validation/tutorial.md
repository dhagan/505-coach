# T16b - Runnable tutorial

Private engineering evidence. Status: **built and checked on made-up data; not reviewed by the owner**. Guide: [docs/tutorial.md](../../docs/tutorial.md).

```sh
python -m coach.tutorial
```

It copies `coach/`, `config/` and six test files into a temporary folder, runs five stages there with the real pipeline runner, and writes `.private/tutorial.html` from that run.

## What the run shows, 2026-12-24

`header_threshold_deg` in `config/tacks-defaults.json` goes from 2 to 4 degrees, in the practice copy only.

| Stage | Runs | After the edit | Output after rerun |
|---|---|---|---|
| Results and comparison boats | `coach.cohorts` | Up to date | Not rerun |
| Tacks, gybes, roundings | `coach.maneuvers.analyse` | Up to date | Not rerun |
| Headers and lifts | `coach.tacks.analyse` | Out of date: settings changed | Changed |
| Answering the wind shifts | `coach.shifts` | Out of date: uses the stage above | Changed |
| Cost of each tack and gybe | `coach.turncost.analyse` | Out of date: reads the same settings file | Identical |

| Result, made-up fleet | At 2 degrees | At 4 degrees |
|---|---|---|
| Minutes on a header | 101.4 | 78.2 |
| Minutes on a lift | 101.4 | 78.2 |
| Minutes near the average wind | 32.5 | 78.9 |
| Times a boat met a header | 51 | 42 |

The 52 tests of these analyses passed before and after the change.

## What was checked

- `tests/test_tutorial.py` runs the whole tutorial once. It checks the stale stages against a fixed list, that only those got new records, the before and after figures against the kept result files, and the recorded hashes.
- Contents of every file in `coach/`, `tests/`, `config/`, `data/`, `plan/` and `docs/` are hashed before and after. Any difference stops the tutorial. Generated Python caches are not counted.
- No page is written when a step fails or a project file changes. Page paths inside the project but outside `.private/` are refused.
- The page was opened in the built-in browser at 1280 and 390 px: no console errors, no sideways scrolling, no clipped tables. The dashboard from a kept practice folder also opened without errors.

## What remains

- T13a loss attribution is still being built, so the tutorial does not cover it.
- Owner review of the wording and the page.
- The viewer still lists the tutorial as not built, and the automated page check does not open it. Both files belong to other sessions; the edits are in this task's report. Until the page check includes it, the browser result above is a manual check.
- Fleet inventory, course, gate and leg stages are not run, because their commands need the original course file or GPS files. Three stages use the adapter `coach/tutorial_stage.py` for the same reason.
- The tutorial runs only the tests of the analyses it uses, not the full suite.
- The list of affected Race 1 stages on the page comes from the declarations in `coach/pipeline.py`. Those stages were not run.
