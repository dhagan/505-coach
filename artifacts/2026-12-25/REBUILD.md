# How to get back here

Written 25 December 2026. Follow this in order and you end up where this project stood tonight.

## What you need

| | |
|---|---|
| The code | `dhagan/505-coach`, branch `debrief-build/claude`, commit `30822c0` |
| The tracks, course files, wind and tide | `dhagan/hayling-vpp`, branch `main`, commit `045bb1c` |
| Python | 3.13 was used here, 3.14 on the owner's computer. Nothing to install: it uses only what comes with Python |
| Node | 22, for two of the tests |

Both repositories are private. The tracks and everything built from them stay in `.private/`, which Git ignores.

## Steps

**1. Get both repositories.**

```sh
git clone https://github.com/dhagan/505-coach && cd 505-coach && git checkout 30822c0
git clone https://github.com/dhagan/hayling-vpp ../hayling-vpp
```

**2. Run the tests.** Expect 527 tests, OK, 1 skipped.

```sh
python -m unittest discover -s tests
```

**3. Get the wind and tide ready.** Put these in one folder, `.private/weather`, which Git ignores:

- every CSV under `hayling-vpp/tractrac/data/WC-Hayling-2026/weather/` (36 files)
- the two `current-*.json` files in `hayling-vpp/analyze-race-v2/data/current/`

```sh
python -m coach.environment_batch config/hayling-environment-sources.json .private/weather .private/environment
```

It checks each file's fingerprint and stops if one is different.

**4. Build the ten races, then build them again.** The second pass lets every race see the others, for the habits and the event targets. Race 1's course file is in `race1-course-with-splits`; the others are in `raceN-course`.

```sh
python -m coach.race ../hayling-vpp/tractrac/data/WC-Hayling-2026/race1-fleet ../hayling-vpp/tractrac/data/WC-Hayling-2026/race1-course-with-splits/course.json --environment .private/environment
```

Do the same for races 2 to 10. On a small two-core machine the first pass took about two minutes a race and the second about one and a quarter.

**5. Check the lineage** of each race. Expect PASS ten times.

```sh
python -m coach.evidence .private/races/hayling-2026-race-1 ../hayling-vpp/tractrac/data/WC-Hayling-2026/race1-fleet --habits .private/races/habits.json --json .private/races/hayling-2026-race-1/evidence.json
```

**6. Compare the answers** with [RESULTS.md](RESULTS.md). They should be word for word the same.

**7. Make the dashboard** and open the home page.

```sh
python -m coach.status
python -m coach.viewer --open
```

[dashboard.html](dashboard.html) is how it looked tonight. Its links to the debriefs do not work from this folder.

## Picking up the work with an AI

Give it this folder and say: *Read README.md, then AGENTS.md, then plan/handoff.md. Continue from NEXT.md. Do not change the requirements or specification without asking me.*

## The branches

| Branch | What it holds |
|---|---|
| `main` | Everything up to `73e95c3` on 25 December |
| `debrief-build/claude` | Everything described here |
| `debrief-interview/chatgpt` | ChatGPT's task list and first version, which this was built on |
| `debrief-interview/claude` | The interview. Same as `main` |
| `backup/chatgpt-before-claude-sync-2026-12-25` | ChatGPT's earlier work, kept whole |
