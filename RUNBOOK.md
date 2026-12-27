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
| `.private/reports/summary-winners.pdf` | Where the winners went, for planning the next day. Every race by wind direction, then one phone-size page a race |
| `.private/reports/summary-questions.html` | Lists to pick from, to ask a new question |
| `.private/races/<race>/debrief.html` | The full debrief, 49 questions |
| `.private/races/<race>/tracks.html` | Tracks and hotspots, larger |
| `.private/races/<race>/pieces.json` | Every boat's race in pieces, and what each piece was worth. The short report, tracks, planning page and questions all read it |
| `.private/races/status.html` | The dashboard: each step, how it went last time, and the Python behind it |
| `.private/logs/` | One log per step and race |

`.private` is never committed.

## Every night after racing

1. Run `sh run.sh -N`. If `EVENT_PAGE` is set it first gets the new races from TracTrac. Then it builds only the races that are not built yet and makes every report again. Building took about two and a half minutes for one new race.
2. If TracTrac can't be reached, put the day's tracks and course file in the tracks folder yourself, named like the others, and run it again.
3. For Mike's report too: `sh run.sh -b "USA 9266" report`
4. For the whole American team, about three minutes:
   ```sh
   for b in 9262 9284 9266 9228 9247 9179 9210 8867; do sh run.sh -b "USA $b" report; done
   ```

**To set up the download once:** put the event's page on tractrac.com in `EVENT_PAGE` in `.private/run.conf`. You need Chrome and a Python with playwright (`python -m pip install playwright`); if that isn't your usual Python, name it in `FETCH_PYTHON`. The downloading is done by the two scripts in `hayling-vpp/tractrac`. **This has been tested only with made-up downloads, not against TracTrac itself.** Try `sh run.sh fetch` on its own first. A race appears only once every boat has arrived, and running it again carries on from where it stopped.

**Wind for a new day is still by hand.** The station files are checked against a list of known files, so a new day's file has to be added to that list (`WEATHER_LIST`). Without it the reports still come out, with the wind direction from the fleet and no wind speed.

If a race was built from incomplete tracks, build it again with `sh run.sh -r "3" build check report`; the report then covers only that race, so finish with `sh run.sh report`.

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
| `sh run.sh -N` | Nightly: get new races, build only those, then report on every race built |
| `sh run.sh fetch` | Only get new races from TracTrac |
| `sh run.sh -1` | One pass, for a quick look. Habits and event targets may be out of date |
| `sh run.sh report` | Only the report, from races already built. Any steps can be named: `weather build check report` |
| `sh run.sh -c my.conf` | Another settings file, used instead of `.private/run.conf`. One for each regatta |
| `sh run.sh -o .private/reports/race10 -r 10 report` | Another name for the report |
| `sh run.sh -n` | Show the plan and stop |
| `sh run.sh test` | The project's own tests |

## Settings

Defaults are in `config/run.conf`, with a note on each. `.private/run.conf` wins over it, and options on the command line win over both.

| Setting | Meaning |
|---|---|
| `TRACKS_ROOT`, `TRACKS_DIR`, `COURSE_FILE` | Where the tracks and courses are. `{n}` is the race number |
| `BOAT` | Whose short report. Empty is our own boat |
| `REGATTA`, `OUT` | The regatta's short name, and the folder for its races, reports and logs. See [A new regatta](#a-new-regatta) |
| `RACES` | Which races. Empty means every race that has tracks |
| `STANDINGS`, `GATE_BOAT`, `OUR_BOAT` | For another regatta: overall places, the gate boat's name in the course file, our sail number there |
| `WEATHER_DIRS`, `WEATHER_LIST` | Wind and tide files, and the list that says which copies are right |
| `PASSES` | 2 lets every race see all the others |
| `EVENT_PAGE`, `FETCH_TOOLS`, `FETCH_PYTHON` | Getting new races from TracTrac. An empty `EVENT_PAGE` means by hand |
| `REPORT`, `PDF` | Where the report goes, and whether to make a PDF |
| `PYTHON`, `CHROME`, `CHROME_FLAGS` | Leave empty unless they are not found |

**How we judge is one file: [`config/coach.conf`](config/coach.conf).** It has 34 numbers, each with a note: who we compare with, what counts as a mistake, how sure we must be, and what the report shows. Change a number and run `sh run.sh`. The run copies it into the technical files in `config/`, so edit only `coach.conf`. A mistake in the file stops the run and says which line.

Most changes need the races built again. If you make only the report, it warns you about races built with other settings.

**Your own questions are in [`config/questions.conf`](config/questions.conf).** One line each: your words, what to look at, and how to split it. Their answers print on the last page of the report. The note at the top of the file lists what you can pick.

## If something goes wrong

The script says which step failed, names its log and ends with "Finished with problems". The other races still run.

| It says | Do this |
|---|---|
| No tracks for race 3 | Set `TRACKS_ROOT` in `.private/run.conf` |
| Weather: FAILED | Read `.private/logs/weather.log`. Usually a file is missing or is a different copy from the one listed |
| Weather: already done, but the files changed | Delete `.private/environment` and run again |
| Race 3: FAILED | Read `.private/logs/race-3.log` |
| Race 3: left out of the report | It could not be built. Read `.private/logs/race-3.log` |
| CHECK FAILED | An answer does not trace back to the tracks. Build that race again. If it still fails, do not use that race's debrief |
| Tracks: not everything arrived | Read `.private/logs/fetch.log`, then run `sh run.sh fetch` again |
| PDF: no browser found | Open the report and print it, or set `CHROME` |

## A new regatta

One small file holds everything that belongs to one regatta. Its races, reports and logs get a folder of their own, so Hayling's stay as they are.

1. Copy the file, with your regatta's name: `cp config/new-regatta.conf .private/oakcliff-2027.conf`
2. Change the three lines at the top of the copy: `REGATTA` (a short name), `TRACKS_ROOT` (the folder of tracks) and `EVENT_PAGE` (or leave it empty).
3. Every night: `sh run.sh -N -c .private/oakcliff-2027.conf`

The reports land in `.private/oakcliff-2027/reports/`. Add `-c` with the same file to any other command on this page.

**What you must supply**

| | What | Without it |
|---|---|---|
| Always | `race1-fleet/`, with one `USA-9252.kml.gz` file per boat | No race |
| Always | `race1-course/course.json`, from the race viewer. The download step gets both | Only a track replay |
| If it asks | `GATE_BOAT`: what the course file calls the start mark that opened the gate. The log names both marks and says how far each moved | The race is not built |
| When there are standings | `STANDINGS`: a CSV with the columns `overall_rank` and `sail`, such as `1,USA 9252`. Every place once, no ties. Update it each night | No side that paid, wind shifts or habits, and nobody marked top ten overall |
| If you have them | Wind and tide files | No wind speed, tide or target speeds. Wind direction comes from the fleet |

Three more, only if you need them: `OUR_BOAT` if you sail under another number, `RACES` if you want only some races, and `TRACKS_DIR` and `COURSE_FILE` if the folders have other names.

**Good to know**

- New standings mean every race is built again that night. Afterwards run it once without `-N`, so the full debrief of the earlier races has the habits too.
- Finishes are in GPS order. Protests and penalties are not in it.
- It works for gate starts only, and the course file has to run from a start line to a finish line.
- Small fleets say less: under 20 boats no side that paid, under 10 no turns or marks columns, under 5 no beats or runs.
- The limits in `config/coach.conf` came from Hayling's top three. They are used everywhere until you change them.
- If a race's log says the start time is outside the tracking, TracTrac has the wrong start time. That race cannot be built by settings alone.
- The download has only been tried with race names like "Race 3". For "Race 3 (Worlds)" the download script in `hayling-vpp/tractrac` stops. Add those tracks by hand.

To try it on a made-up regatta: `python tests/made_up_regatta.py /tmp/made-up` writes the tracks for three races.
