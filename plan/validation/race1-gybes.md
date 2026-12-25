# T29 for runs - Race 1, gybes and the side of the run

Private engineering evidence for question 20. Status: **implemented, not yet in the pipeline or on the page; owner review pending**. Nobody has checked these by hand.

**Left and right are looking downwind** at the leeward mark or gate.

## Method

`coach/gybes.py`, thresholds in `config/gybes-defaults.json`.

1. One middle line per run for the whole fleet: from the middle of where boats began it to the leeward mark, or the middle of the gate. Within 50 m counts as the middle.
2. A gybe is a change between two courses each held for 12 s or more. It takes its time from the detected gybe where there is one, otherwise from the middle of the change. Its place is how far down the run, and how far left or right. A gybe hidden by a GPS gap keeps its time range but has no place.
3. The longer gybe is the one that needs more than 55% of the route, from the fleet's average courses.
4. Did a side pay? Same test as the beats: how far right each boat sailed against its leg time, after allowing for regatta standing. It is then tried again among boats with the same number of gybes, because holding one side also saves gybes.
5. Headers and lifts: the beat's own test is tried on each run and its result kept. None are claimed.

## Race 1

| | USA 9252 | Race top 15 | Overall top 15 | Fleet |
|---|---:|---:|---:|---:|
| Leg 3: gybes | 3 | 1 | 1 | 1 |
| Leg 3: first gybe after | 1:40 | 3:20 | 3:18 | 3:33 |
| Leg 3: average place | 99 m right | 458 m right | 439 m right | 410 m right |
| Leg 3: time | 8:47 | 8:27 | 8:27 | 9:14 |
| Leg 5: gybes | 1 | 1 | 1.5 | 1 |
| Leg 5: first gybe after | 5:42 | 5:20 | 5:05 | 5:45 |
| Leg 5: average place | 685 m right | 572 m right | 503 m right | 564 m right |
| Leg 5: time | 10:34 | 10:13 | 10:16 | 10:52 |

Group figures are middle values, from 13 to 15 top boats and 78 or 79 in the fleet.

USA 9252's gybes:

| Leg | Time (UTC) | Onto | Down the run | Place |
|---|---|---|---:|---|
| 3 | 12:34:05 | port | 17% | 456 m right |
| 3 | 12:37:20 | starboard | 59% | 338 m left |
| 3 | 12:39:44 | port | 85% | 342 m right |
| 5 | 13:09:05 | port | 60% | 1,405 m right |

- **Leg 3: holding starboard out to the right and gybing once went with a faster run.** The link is strong (chance 0.05%, 79 boats). USA 9252 gybed early, crossed to the left and gybed three times.
- **It cannot be said whether it was the side or the extra gybes.** Among the 48 boats that gybed once, further right made no clear difference (chance 47%).
- "Long gybe later paid" on leg 3 (chance 0.3%) is the same finding seen another way, not a second one.
- An early gybe was not always slow. GER 9251 and FRA 9270 sailed the same three-gybe pattern in 8:30 and 8:46.
- **Leg 5: no side clearly paid** (chance 96%). USA 9252 sailed much as the top boats did, so the side does not explain the slower time.
- Port was only just the longer gybe on leg 3 (56%), and starboard on leg 5 (56%).

## Headers and lifts downwind: not supported

- The test needs port and starboard boats to swing the same way together. On both runs they moved opposite ways: agreement -0.82 on leg 3 and -0.63 on leg 5, against at least +0.5 needed.
- That pattern means boats on both gybes sailed lower or higher at the same time. More or less wind would do that; GPS cannot say.
- **This does not mean the wind was steady.** With a made-up swing added to the real tracks, 5 and 10 degrees were missed on both runs and only 15 degrees was seen.
- In the few minutes when boats were also on a beat, the run's wind estimate was between 3 degrees less and 2 degrees more than the beat's on leg 3, and 5 to 7 degrees more on leg 5. A tide or a difference between the courses sailed could cause that.
- So whether a gybe was well timed for the wind cannot be answered.

## Checks

- **Second method for USA 9252:** raw KML text read by a separate script, own map projection, and a line drawn between the marks instead of from the fleet. All four gybes matched within 2 s, 3 m sideways and 1% of the run.
- Time on each gybe equals the pipeline's `tacks.json` exactly for all 160 boat-legs.
- 31 of 231 gybes have no detected maneuver behind them. Most are slow gybes T10b is known to miss.
- Shuffling where boats sailed gave a false "clear" 4 to 5 times in 100 for the side, and 7 to 8 in 100 for the long gybe. About 5 is expected.
- Thresholds: middle 25 or 100 m, GPS support 80%, held course 6 or 24 s, smallest side angle 8 or 22 degrees and shift window 60 or 240 s changed no verdict above. USA 9252 kept 3 and 1 gybes throughout. At a 60% long-gybe threshold neither run has a longer gybe, so that part is weak.
- Two runs were byte-identical (`185c873c7291...`).

## Limits

- Nearly the whole fleet went right on both runs. This compares further right with less far right; it says little about the left.
- A link across the fleet in one race is not proof that the side was faster.
- Overstanding the gate or mark on the last gybe is not measured.

## Owner must review

1. Why did you gybe at 12:34, about a minute and a half into leg 3?
2. Do you want gybing too late for the mark measured, as on the beats?
