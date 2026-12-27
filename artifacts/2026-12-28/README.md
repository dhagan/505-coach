# Status

As of 28 December 2026. All of it is merged into `main`.

**In short:** the code is finished except for trying it for real. What is left needs you.

## Done

- All ten Hayling races, run from start to finish. Every full debrief answer traces back to its GPS points.
- The [short report](USA%209252%20Hayling%20short%20report.pdf): three pages a race, with the write-up cut to one page.
- The same report for the other eight American boats, in [US team](US%20team).
- Mark roundings: how you rounded against how the top ten rounded the same mark.
- An independent check of the report numbers. The numbers held; some wrong words were fixed.
- The nightly run, alone. A practice night with two new races took 8 min 33 s, without the download.
- Another regatta: works on a made-up one, by filling in one small file.
- 591 tests pass.

## Not tried for real

- Getting tracks from TracTrac.
- A new day's wind: drop in the file and it is checked and used. Downloading it is untested.
- A real second regatta, and Windows.

## Waiting on you

1. Go over Race 1. Is the three-page shape right?
2. Try `sh run.sh fetch` on your computer.
3. Small choices, below.

## Small choices

- **Speed and angle in the tracks.** They use a different method from the report, and 27 of 104 pieces differ. The check backs the report's.
- **Missed turns.** A few are missed, such as one tack in Race 6 Beat 1. Races 7 to 10 miss some gybes.
- **Asterisked pieces** are in the leg totals. Leave them in or take them out?
- **A damaged track** stops its whole race. Leave out only that boat?
- **A wind file saved at lunch** blocks that day's fuller one. Take the longer file if the start of it matches?
- **Leaders.** The short report uses the top ten, the full debrief the top 15.
