# Status

As of 28 December 2026. `main` has everything up to the morning. The changes under Since the merge are on the build branch.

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

## Since the merge

- The phone tracks and the report now give the same speed and angle for the same piece. The report's numbers did not change.
- A damaged track leaves out only that boat, and the pages name it. A good copy arriving later rebuilds the race.
- A fuller wind file replaces the one saved at lunch, if what was already recorded is the same in both.

## Not tried for real

- Getting tracks from TracTrac.
- A new day's wind: drop in the file and it is checked and used. Downloading it is untested.
- A real second regatta, and Windows.

## Waiting on you

1. Go over Race 1. Is the three-page shape right?
2. Try `sh run.sh fetch` on your computer.
3. Small choices, below.

## Small choices

- **Missed tacks and gybes.** Fixed on the branch `work/turns`, not used yet because it changes numbers. On a hand-checked sample, misses fell from 40 to 13 of 476. USA 9252 gains four turns: a tack in Race 2 Beat 2, Race 6 Beat 1 and Race 8 Beat 1, and a gybe in Race 10 Run 2. One new mistake: too many tacks, Race 8 Beat 1, -6.7 BL. Use it?

- **Asterisked pieces** are in the leg totals. Leave them in or take them out? It changes seven of USA 9252's legs, most of all Race 2 Beat 2 (-128 or -90 BL) and Race 8 Beat 1 (-56 or -26 BL).
- **Leaders.** The short report uses the top ten, the full debrief the top 15.
- **Damaged tracks.** One no longer stops a race. With more than seven, the race is left out. Is seven right?
