# Runbook

How to run the analysis yourself. No AI is used at any step. It is plain Python and fixed rules, so the same tracks always give the same answers.

## Run it

```sh
sh run.sh
```

That runs four steps in order: weather, build, check, report. One race takes about a minute and a quarter per pass, so ten races at two passes take about half an hour.

When it ends you have:

| File | What it is |
|---|---|
| `.private/reports/summary.html` and `.pdf` | The short report: a summary and a hotspot map for each race, then which side paid, then the regatta summary |
| `.private/reports/summary-tracks.pdf` | Every beat and run on its own phone-size page: the plot, then what each piece gained or lost |
| `.private/reports/summary-tracks.html` | The same tracks to tap through |
| `.private/races/<race>/debrief.html` | The full debrief, 49 questions |
| `.private/races/<race>/tracks.html` | Tracks and hotspots, larger |
| `.private/races/status.html` | The dashboard |
| `.private/logs/` | One log per step and race |

`.private` is never committed.

## Every night after racing

1. Put the day's tracks and course file in the tracks folder, named like the others.
2. Run `sh run.sh -N`. It finds the races that are not built yet, builds only those, and makes the whole report again. In a test, one new race took about two and a half minutes in all.
3. For Mike's report too: `sh run.sh -b "USA 9266" report`
4. For the whole American team, about three minutes:
   ```sh
   for b in 9262 9284 9266 9228 9247 9179 9210 8867; do sh run.sh -b "USA $b" report; done
   ```

The tracks still have to be downloaded by hand. If a race was built from incomplete tracks, build it again with `sh run.sh -r "3" build check report`; the report then covers only that race, so finish with `sh run.sh report`.

## First time on a computer

1. Install Python 3.11 or newer. Nothing else is needed, apart from Chrome, Chromium or Edge if you want the PDF.
2. Put the `hayling-vpp` repository beside this one. If it is somewhere else, copy the settings file and change the paths in the copy:
   ```sh
   mkdir -p .private && cp config/run.conf .private/run.conf
   ```
3. See what it would do, without doing it: `sh run.sh -n`

On Windows, run these in Git Bash, which comes with Git for Windows. That has not been tried yet.

## Options

| Command | What it does |
|---|---|
| `sh run.sh -r "1 10"` | Only races 1 and 10. The report then covers only those two |
| `sh run.sh -b "USA 9266" report` | The short report for another boat, from races already built. Takes under a minute. It goes in `.private/reports/usa-9266.pdf`. The full debrief is only for our boat |
| `sh run.sh -N` | Nightly: build only the new races, then report on every race built |
| `sh run.sh -1` | One pass, for a quick look. Habits and event targets may be out of date |
| `sh run.sh report` | Only the report, from races already built. Any steps can be named: `weather build check report` |
| `sh run.sh -c my.conf` | Another settings file, used instead of `.private/run.conf` |
| `sh run.sh -o .private/reports/race10 -r 10 report` | Another name for the report |
| `sh run.sh -n` | Show the plan and stop |
| `sh run.sh test` | The project's own tests |

## Settings

Defaults are in `config/run.conf`, with a note on each. `.private/run.conf` wins over it, and options on the command line win over both.

| Setting | Meaning |
|---|---|
| `TRACKS_ROOT`, `TRACKS_DIR`, `COURSE_FILE` | Where the tracks and courses are. `{n}` is the race number |
| `BOAT` | Whose short report. Empty is our own boat |
| `RACES`, `RACE_NAME` | Which races, and the name each one is built under |
| `WEATHER_DIRS`, `WEATHER_LIST` | Wind and tide files, and the list that says which copies are right |
| `PASSES` | 2 lets every race see all the others |
| `REPORT`, `PDF` | Where the report goes, and whether to make a PDF |
| `PYTHON`, `CHROME`, `CHROME_FLAGS` | Leave empty unless they are not found |

**How we judge is one file: [`config/coach.conf`](config/coach.conf).** It has 34 numbers, each with a note: who we compare with, what counts as a mistake, how sure we must be, and what the report shows. Change a number and run `sh run.sh`. The run copies it into the technical files in `config/`, so edit only `coach.conf`. A mistake in the file stops the run and says which line.

Most changes need the races built again. If you make only the report, it warns you about races built with other settings.

## If something goes wrong

The script says which step failed, names its log and ends with "Finished with problems". The other races still run.

| It says | Do this |
|---|---|
| No tracks for race 3 | Set `TRACKS_ROOT` in `.private/run.conf` |
| Weather: FAILED | Read `.private/logs/weather.log`. Usually a file is missing or is a different copy from the one listed |
| Weather: already done, but the files changed | Delete `.private/environment` and run again |
| Race 3: FAILED | Read `.private/logs/race-3.log` |
| CHECK FAILED | An answer does not trace back to the tracks. Build that race again. If it still fails, do not use that race's debrief |
| PDF: no browser found | Open the report and print it, or set `CHROME` |

## Another regatta

Make a settings file for it with its own paths and race names, and run with `-c`. Not ready yet: the limits come from Hayling's top three, the wind station is Chimet, and the results are Hayling's. Those have to be replaced for each event.
