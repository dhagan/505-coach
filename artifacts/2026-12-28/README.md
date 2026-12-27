# Status

As of 27 December 2026, commit `5bd8b1f`.

**In short:** it is built and it runs on all ten Hayling races. You have not checked the answers yet. That is the main thing left.

## Done

- The full debrief: 49 questions a race, 450 of 490 answered. The rest say "not enough data".
- Every one of those answers traces back to GPS points, in all ten races.
- The short report, the phone tracks, where the winners went, and the questions page.
- One command runs it all: `sh run.sh`.
- 559 tests pass.

**Task list, 69 items:** 5 done, 61 built and waiting for your review, 1 part done, 2 open.

## Left

- Getting tracks from TracTrac: built, never tried on the real site.
- Wind for a new day: still added by hand.
- Another regatta: not ready.
- The time from the finish to the report: not measured.
- Published results for Races 2 to 10: not loaded, so those places come from GPS.

## Waiting on you

1. **Read the Race 1 debrief** and say what is wrong. It is `.private/races/hayling-2026-race-1/debrief.html`.
2. Say if the [short report](../2026-12-27/USA%209252%20Hayling%20short%20report.pdf) is right.
3. Leaders: the short report uses the top ten, the full debrief the top 15. One or both?
4. Try `sh run.sh fetch` on your computer.
5. Say when to merge into `main`. It is 8 commits behind.
