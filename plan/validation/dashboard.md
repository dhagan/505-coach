# T16a - Pipeline runner and developer dashboard

Private engineering evidence. Status: **scaffold implemented; not reviewed**. R10 stays open: the tutorial (T16b) and stages for later tasks do not exist yet.

## Run it

```sh
python -m coach.pipeline run --inputs <private-inputs> --fleet <race1-fleet>
python -m coach.pipeline test
python -m coach.dashboard
```

Then open `.private/pipeline/dashboard.html` in a browser. It is one file with no network requests.

- `--inputs` holds `manifest.csv`, `course-r1-original.json` and `splits/01.csv` to `06.csv`.
- `--environment <dir>` adds the 37 pinned wind and current files. Without it that stage is skipped and shows as not run.
- `run` executes only stages that are not current, upstream first. Name stages to limit it; `--force` reruns current ones. It exits 1 if anything requested failed or was skipped.
- `python -m coach.pipeline status` prints the same judgement as the page and runs nothing.

Outputs go to `.private/pipeline/`, with manifests in `manifests/<stage>.json` (`stage-manifest-1`). Paths under `docs/` are refused.

## What a manifest records

Command, exit code, start time and duration, Python version, commit, branch and uncommitted files; SHA-256 and size of each input and output; output schema versions as read from the output; configuration hashes and schema versions; hashes of the stage module and every `coach` module it imports, directly or indirectly; upstream output hashes; and the log. The test manifest records unittest's own counts, failures and skip reasons.

## How status is decided

Status is never stored. Each `status` or dashboard run re-hashes what the manifest names.

| Status | Meaning |
|---|---|
| Current | The run succeeded and every recorded hash still matches, here and upstream |
| Stale | The run succeeded, but an input, output, configuration file, code file or the command changed, or an upstream stage is not current |
| Failed | Non-zero exit, no output, something changed while it ran, or an unreadable manifest |
| Not run | No manifest, even if an output file exists |

A failed run keeps no output of its own, and stays failed until rerun. The test result goes stale when anything in `coach/`, `tests/`, `config/` or `data/` changes.

## Validation on Race 1, 2026-12-24

- Seven of eight stages ran on the real inputs. Wind and current did not: its source commit is not in the local `hayling-vpp` clone, so the input files were unavailable.
- Fleet inventory and course window equal the earlier private artifacts. The leg graph equals `legs3a.json` apart from recorded inventory and configuration hashes (line endings, see below). The split check reproduces the committed [control summary](race1-legs-split-check.json).
- Changing `mark_passage_radius_m` made the leg graph stale, and the split check stale through it; the other five stages that had run stayed current. Setting it to 0 made the leg stage fail with its own error message, and the split check was skipped. The setting was then restored and the leg stage rerun; its output was byte-identical, so the split check was current again without rerunning.
- The page was checked in a browser at desktop and phone width, light colours only.
- Tests in `tests/test_dashboard.py` run a small real package through the runner and cover current, stale, downstream-stale, failed and not-run stages, plus altered outputs, corrupt manifests and failing test suites.

## Limits

- The page is a snapshot. It shows when and at which revision it was generated; regenerate it to see later changes.
- "Current" means reproducible bookkeeping, not that a result is correct or reviewed. Review status stays in the validation notes.
- Hashes cover raw bytes, so a checkout with different line endings counts as a change. It can cause a needless rerun, not a missed one.
- The Python version is recorded but does not make a stage stale. Modules loaded by means other than `import` must be listed as assets.
- Only the latest manifest per stage is kept, and paths in it are absolute, so moving the inputs or output directory makes stages stale.
- Do not run two pipelines into the same output directory at once.
- Only Race 1 is declared. Add a stage by adding one `Stage` entry to `RACE1` in `coach/pipeline.py`; the runner, status and diagram pick it up.
- Manifests, logs and pages contain local paths and link to private tracks. Keep them in `.private/`.
