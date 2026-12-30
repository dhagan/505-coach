# Tutorial: from tracks to a debrief

Four short parts: build a debrief, follow one answer back to the water, change one rule, and see where the project stands. The example is Race 1 at Hayling, USA 9252. The times are UTC.

There is a second tutorial, [change one setting and see what follows](tutorial.md), on a made-up race. It needs no tracks.

## The map

`sh run.sh` runs these steps in order. The dashboard shows the same map with how the last run went. This tutorial is how it works.

| | Step in `run.sh` | What happens | Python in `coach/` |
|---|---|---|---|
| 1 | fetch | **Get the tracks.** New races from TracTrac: the course file and every boat's track | `fetch` |
| 2 | weather | **Get the wind and tide ready.** Station readings and tide models, checked against a list. A new day's file is checked and added by itself | `weather`, `environment`, `environment_batch`, `tide` |
| 3 | build | **Read the tracks.** Every GPS point, checked and put in order | `kml`, `ingest`, `inspect_track`, `fleet_inventory`, `observations` |
| 4 | build | **Find the race.** Results, start gate, marks and legs | `race`, `due`, `races`, `config`, `cohorts`, `course_context`, `gate`, `legs`, `split_check`, `race_inputs` |
| 5 | build | **Find the turns.** Tacks, gybes, roundings, port and starboard | `maneuvers`, `tacks`, `chain` |
| 6 | build | **Measure.** One file for each thing we measure | `lengths`, `start`, `straightline`, `heldspeed`, `turncost`, `roundings`, `places`, `timesplit`, `courseside`, `gybes`, `gatechoice`, `laylines`, `topcone`, `conditions`, `windcheck`, `fleet_wind`, `shifts`, `polar_curve`, `targets`, `inversion`, `habits`, `ledger` |
| 7 | build | **Answer the questions.** The full debrief. Fixed rules pick the words | `debrief`, `debrief_rules`, `target_card`, `overlay`, `results`, `replay` |
| 8 | check | **Follow every answer back.** From each answer to the GPS points under it | `evidence` |
| 9 | report | **Work out what each piece was worth.** Against the top ten and the boats near you, the wind shifts*, and which side had more pressure | `index`, `gains`, `shiftcost`, `pressure` |
| 10 | report | **Make the pages.** Short report, tracks, where the winners went, questions, and the dashboard | `summary`, `agree`, `route`, `trackview`, `winners`, `questions`, `runmap`, `status` |
| 11 |  | **Behind every step.** Settings, keeping steps up to date, and the older pages for looking inside | `settings`, `pipeline`, `dashboard`, `viewer`, `tutorial`, `tutorial_stage` |

The one record behind the short report, the tracks, the planning page and the questions is `pieces.json` in each race folder. It holds every boat's race cut into pieces: straight parts on port or starboard, turns and roundings. Each piece has what it gained or lost.

## 1. Build a debrief

You need three things:

| | For Race 1 |
|---|---|
| The folder of boat tracks | `race1-fleet` in Hayling VPP, `tractrac/data/WC-Hayling-2026` |
| The race's `course.json` | `race1-course-with-splits` beside it |
| The wind and tide files, once for the whole event | See below |

Get the wind and tide ready. Put any new station files in `.private/weather`, then:

```sh
sh run.sh weather
```

Then build the race:

```sh
python -m coach.race <race1-fleet> <course.json> --environment .private/environment --open
```

It takes one to four minutes and says what it could not do. Leave out the wind files and it still works, but the wind, tide and target questions say what is missing.

Everything lands in `.private/races/hayling-2026-race-1/`. Open `debrief.html`, or run `python -m coach.viewer --open` for the home page with every race.

**Building several races?** Build them all, then build them all again. The habits and the event targets compare races, so the first ones need the later ones to exist. The second time is quicker.

## 2. Follow one answer back to the water

Question E15: *Did we have any slow tacks or gybes?*

> Yes, 1: gybe 1 on leg 5, 55% in, 1422 m to the mark, cost 9.4 BL; our others usually cost 3.8.

1. **Open "Evidence" under the answer.** It lists files and row numbers. One is `turncost.json#/turns/938`.
2. **Open that row.** It says: a gybe on leg 5, from 13:09:01 to 13:09:10, 47.6 m lost. A boat length is 5.05 m, so that is 9.4 boat lengths.
3. **The row names its track points,** 1273 to 1285, and the fingerprint of the track file they came from.
4. **That fingerprint is the original file,** `USA-9252.kml.gz`, listed in `fleet_inventory.json`.

The row number changes if the race is built again with different settings. The time and the track points do not.

You do not have to do that by hand. This follows every answer the same way:

```sh
python -m coach.evidence .private/races/hayling-2026-race-1 <race1-fleet> --habits .private/races/habits.json --json .private/races/hayling-2026-race-1/evidence.json
```

It ends with PASS or FAIL. It proves that each answer rests on real rows and real track points. It does not prove the rule was a good one. That is what reading the debrief is for.

## 3. Change one rule

*Too many gybes* means more than one over the leaders, because that is how much the regatta's top three usually differed. The limit is in `config/debrief-errors-defaults.json`:

```json
"extra_gybes": 1
```

Change it to 2, save, and write the debrief again under a new name. This does not rebuild the race:

```sh
python -m coach.debrief .private/races/hayling-2026-race-1 .private/try.html --habits .private/races/hayling-2026-race-1/habits.json
```

Two answers change, and nothing else:

| | With 1 | With 2 |
|---|---|---|
| E13 Did we gybe too much? | Yes on leg 3 | About the same |
| E17 How do we fix it? | Has the line about gybing too much | That line is gone |

We sailed the same race. Only the word "too much" moved. **Put it back to 1 when you are done.** Where each limit comes from is in [top-three-limits.md](../plan/validation/top-three-limits.md).

Some settings are used earlier, while the race is being measured. Those need `coach.race` again, and it reruns only the parts that depend on them.

## 4. See where the project stands

The dashboard is `.private/races/status.html`. Every run makes it again. It starts with the map above and how each step went last time, then which races have a debrief, which questions get an answer, whether each race passes the lineage check, and the state of every task.

There is also an older page for one race's calculation stages: `python -m coach.dashboard`.

## Where things are

| To change | Look in |
|---|---|
| A question or its order | `plan/requirements.md`, then `config/debrief-questions.json`. Ask the owner first |
| The words of an answer | `coach/debrief_rules/`, one file per section |
| A limit | `config/` |
| How something is measured | The code named in the table in `plan/specification.md` |
| Boat lengths | `coach/lengths.py` |

After any change: `python -m unittest discover -s tests`.
