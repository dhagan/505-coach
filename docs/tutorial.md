# Tutorial: change one setting and see what follows

This tutorial shows how the coach keeps its results honest. You change one number, see which results are no longer up to date, recalculate only those, and compare.

It uses a made-up race. It does not need your tracks, and it does not change your project or your race results.

## Run it

Open a terminal in the project folder and type:

```sh
python -m coach.tutorial
```

It takes about 20 seconds. Each step is explained on screen as it happens. At the end it writes a page, `.private/tutorial.html`, with the same steps and figures. Open that file in a browser.

## What you will see

1. **A practice copy.** The program copies itself into a temporary folder and makes up a race with 12 boats.
2. **Every stage runs once.** A stage is one part of the calculation, such as finding the tacks. Each stage keeps a record of what it used.
3. **One setting changes.** The setting says how far the wind must swing before the coach calls it a header or a lift. It goes from 2 degrees to 4.
4. **Some stages go out of date.** Three of the five do. The other two do not use that setting.
5. **Only those three run again.**
6. **Before and after.** Fewer minutes count as headers and lifts. The boats sailed the same tracks, so only the definition changed.
7. **The tests run again.** They check that the calculations still behave as designed.
8. **The evidence.** You see which files hold the results, and how to tell which settings produced them.

## What to take from it

- **Out of date** means a result may have changed. It does not mean the result is wrong. In the tutorial, one stage runs again and gives the same answer.
- **Passing tests** mean the program works as designed. They do not tell you which setting is better for sailing.
- A different setting can change a result without anything different happening on the water.

## Keep the practice files

The practice folder is deleted at the end. To keep it, name a new folder:

```sh
python -m coach.tutorial --keep .private/tutorial-practice
```

Then open `results/dashboard.html` inside that folder. You can delete the folder when you are done.

## If it stops

It stops with a message, and writes no page, if any step does not go as described. An older page may still be there; the date near the top says when it was written. The usual cause is a project file being saved while the tutorial runs. Run it again.

## What it does not cover

- Where time was lost on each leg. That part (task T13a) is still being built.
- The stages that read GPS files, the course and the legs. They need real race files.
- Which setting is right for your race.

## For developers

**Files**

| File | Purpose |
|---|---|
| `coach/tutorial.py` | The steps, the checks between them, and the page |
| `coach/tutorial_stage.py` | Runs the real maneuver, tack and turn-cost analyses on made-up input |
| `tests/test_tutorial.py` | Runs the whole tutorial once and checks its files independently |

**What is real.** The runner, manifests, hashing, status and test record all come from `coach/pipeline.py`, and the dashboard from `coach/dashboard.py`. `coach.cohorts` and `coach.shifts` run through their normal commands. The tracks come from `tests/test_tacks.py` and `tests/test_maneuvers.py`.

**What is different.** The real commands for maneuvers, tacks and turn cost accept only the original course file, checked by its Git blob hash. `coach/tutorial_stage.py` calls the same `analyse` functions without that check, so its outputs carry no `provenance` block. On a real race that block holds the settings hash, so a rerun changes the output hash even when no figure changes.

**Same steps on Race 1.** Edit a file in `config/`, then:

```sh
python -m coach.pipeline status
python -m coach.pipeline run --inputs <private-inputs> --fleet <race1-fleet>
python -m coach.pipeline test
python -m coach.dashboard
```

`status` runs nothing. `run` skips every stage that is still current. The pipeline keeps only the latest output, so copy the old one first if you want to compare. Restore the setting and run again to go back. See the [pipeline notes](../plan/validation/dashboard.md) for how status is decided.

**Changing the tutorial.** The setting, new value and stage list are at the top of `coach/tutorial.py`. After each step it checks what happened against the stage declarations. If a default or a dependency changes, it stops instead of describing something that did not happen. `--page` writes the page elsewhere; other project folders are refused.
