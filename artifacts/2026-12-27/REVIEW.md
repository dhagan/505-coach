# Review: what we think we are building

A same-day race debrief for a 505 crew, made from GPS tracks. It says where we gained and lost against the leaders, in boat lengths, and why. No AI: the same tracks always give the same answers.

## My view

The measuring works. The product is too big, and it is weak on "why". I would make the short report the product, keep the 49-question debrief behind it as evidence, and spend the next effort on the losses we cannot explain.

## What goes in and what comes out

**In:** every boat's GPS track, the course file, results, shore wind stations and a tide model.

**Out:** the short report (two pages a race), the full debrief (49 questions), a tracks and hotspots page, a target card and a dashboard.

## Rules it follows

- Gains and losses in boat lengths. No tide correction in the debrief.
- Limits come from how the regatta's top three sailed, or from the owner.
- "Not known" or "Not enough data" where the tracks cannot say.
- Tracks and reports stay private.

## What works

- All ten Hayling races build, and repeat builds match.
- Every answer in the full debrief traces back to GPS points.
- It runs from one command.

## What does not

1. **Most of the loss is unexplained.** Beats and runs cost 836 BL over the event. The start, speed, angle, turns and marks explain 367. The other 469, or 56%, is "rest": side, wind, lanes and whatever we cannot measure.
2. **"Why" is thin.** For 22 of 39 beats and runs we cannot say why the leaders went where they did. The nearest wind station, Chimet, is about a mile out to sea but not on the course.
3. **The owner has not checked it.** No answer has been compared line by line with what the crew remembers.
4. **The short report is not traced yet.** It uses the checked data, but its own sums have only basic tests and no links back to track points.
5. **Two sets of rules.** Top 15 against top ten, and late at 2 BL against 3 BL. One race can get two answers.
6. **Only Hayling works.** Limits, results and the wind station belong to that event.
7. **One regatta is a small sample.** Habits rest on ten races in one week.

## What I would do next, in order

1. The owner reads one race of the short report and says what is wrong.
2. Settle one leader group and one late-start limit for both reports.
3. Trace the short report's numbers to track points.
4. Test whether wind shifts and lanes, worked out from the fleet's tracks, explain part of the 469 BL.
5. Load a second regatta.

I would add no more questions to the full debrief until then.

## Decisions for the owner

| Decision | My recommendation |
|---|---|
| Is the short report the main product? | Yes |
| Leaders: top ten or top 15? | Top ten for gains and losses. Keep 15 for targets, which need more boats |
| Late start: 2 BL or 3 BL? | 3 BL, as he called 2.6 good |
| Merge the build branch into `main`? | Yes, after he has looked at the report |
