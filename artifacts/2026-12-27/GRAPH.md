# The graph: what we need and why

Design proposal, 27 December 2026. Tested with throwaway code on all ten Hayling races. The chain (`coach/chain.py`) and the gains (`coach/gains.py`) are now built, and the phone track page reads from them.

## In short

Keep one record of what each boat did, as a chain of pieces. Work everything else out from it.

**Tracks -> chain -> index -> measures -> report**

| Layer | What it holds | Who writes it |
|---|---|---|
| 1. Tracks | Every boat's GPS points | The tracker. Never changed |
| 2. Chain | Each boat's race as straight parts, turns and roundings, end to end | One program. The only truth about what a boat did |
| 3. Index | Every boat lined up, so any two can be compared | Always made from 1 and 2 |
| 4. Race marks | Things that belong to the race, not a boat: wind shifts*, tide, gate times | Worked out from the fleet. Estimates carry an asterisk |
| 5. Measures | One number or word per piece: BL, speed, angle, side | Each has a name, a version and its evidence |

## What the owner asked for

- Where did we gain and lose, and why
- Where the winners went, for planning the next day
- Wind shifts marked, very carefully, with an asterisk
- Best guess with an asterisk when the GPS can't settle something
- New questions by picking simple filters, without AI
- No labels on the plot. A short code in the table at most: HF is higher and faster, LS is lower and slower; downwind, DF is deeper and faster

Assumed, as these were not answered: pieces add up exactly to the leg, and filters reach across the whole regatta.

## Five ideas that carry the design

**1. The chain holds only what the boat did.** Start, S, tack, P, tack, S, top mark. No opinions and no comparisons, so it rarely has to change.

**2. Compare over the same water, not turn by turn.** Boats turn a different number of times in different places. Motorsport settled this long ago by lining laps up by position, not time. Your pieces cut the leg; the top ten are timed over the same stretches.

**3. One typical top-ten boat all the way down the leg.** Today each part uses whichever leader was typical there, so the parts don't add up. Following one typical boat makes them add up exactly.

**4. A shift belongs to the race, not to a boat.** It is laid over the chain, and the report cuts a tack there when showing it. If the shift estimate improves, no chain has to be rebuilt.

**5. A new question is a filter, and a new fact is a new measure.** "Port tack, beats, over 12 kn" needs no new code. A new fact, such as distance to the nearest boat, is one more column. The chain does not change either way.

## What the tests showed

| Test | Result |
|---|---|
| Can every boat be a chain with no gaps or overlaps? | Yes: 24,034 pieces, all ten races |
| Are the turns clean? | 98 of 6,623 back-to-back pairs don't change side. 85 of those have an unnamed turn between them |
| Do pieces add up to the leg? | Exactly, on all 4,906 boat-legs. The old way was off by 0.5 BL usually, more than 5.4 BL on one leg in ten, and 49 BL at worst |
| Do the leaders agree on our gains and losses? | Of our 118 pieces of 5 BL or more, at least 80% of the leaders agree on 106 |
| Is it fast? | About 36 seconds for all boats in all ten races, tracks included |
| Is it small? | 3.8 MB for every piece, before measures. The old index was about 536 MB |
| Are filters fast? | About 2 thousandths of a second |

### Race 10, Run 2

| Piece | BL |
|---|---:|
| S, top mark to gybe 1 | -34 |
| P, gybe 1 to gybe 2 | -41 |
| S, gybe 2 to gybe 3 | -9 |
| P, gybe 3 to the gate | -26 |
| Four gybes | -4 |
| **The leg** | **-114** |

The test measured each leader's own time on the leg. The built version follows the typical leader's clock through the whole race, so legs add up as well as pieces. It gives -128 here, the same as the report.

## What a shift is worth*

Sailors know the rule: the boat nearer the new wind gains, by how far apart the boats are sideways times the size of the shift. Written as maths it is exact, so the only doubt is how well we know the wind.

We took the wind from the fleet's own angles, worked out what each shift should have given each boat, and compared that with who really gained, allowing for how good each boat is.

- **On beats where the shift is trusted, it works:** seven beats, 542 boat-legs. For each 1 BL the rule predicts, boats gained 1.2 BL. The link is moderate (correlation 0.57).
- **Race 2, Beat 2 is the big one.** The wind went right. The rule explains most of who gained (0.88), and gives us **-64 BL***.
- **It is not proof everywhere.** On all 20 beats, 10 pass the test for luck, 7 lean the right way without passing, and 3 lean the wrong way.
- **Runs: not possible yet.** The fleet's angles don't give a wind direction there.

**Rules for using it:** always an asterisk; its own column, never added to the measured total; shown only on beats where the shift is trusted **and** the beat passes the test for luck. On these ten races that leaves three beats: Race 2 Beat 2, Race 3 Beat 2 and Race 7 Beat 1.

**A weakness:** the wind comes from the same boats we test it on. It should be checked again with half the fleet giving the wind and the other half tested.

## Where the winners went

Every boat gets a chain, so this comes from the same record. For each leg: which side the top ten took first, their long tack, how many turns, which gate, and whether that side paid. Then the same for the whole regatta, by wind strength and direction and by tide, as a page for planning the next day.

Two different things must stay apart: **where the winners went** and **which side paid**. Good boats can win from the wrong side.

## What keeps it accurate

A race stops with a clear message if any of these fail:

1. Pieces cover the race with no gaps and no overlaps
2. Pieces add up to the leg
3. Every number traces back to GPS points
4. The index was made from this exact chain

Port and starboard should alternate. Where they don't, the piece keeps our best guess and gets an asterisk.

## What makes it last

- **Names that don't move.** A piece is named by race, boat and start time, not "gybe 3". Finding a missed gybe won't rename the ones after it.
- **Plain JSON files**, readable without our program, with a version in each.
- **Nothing true only at Hayling** in the chain.
- **One writer.** The old project kept its graph and index apart, and they came to disagree on the start, the wind and the tack labels.

## What we looked at and turned down

| Option | Why not |
|---|---|
| A graph database | Our questions are filters and sums, not hunts through links. It adds a program to run |
| The old race index | Very large, and built apart from the graph |
| Matching our tack 2 with their tack 2 | They are not the same event |
| Cutting the chain at shifts | It would mix an estimate into the record |
| A database now | 3.8 MB doesn't need one. SQLite later, when there are several regattas |

## Not solved yet

- **The first piece of Beat 1: solved.** The test gave us a false +52 BL in Race 10. The gate boat now stands in for a leader who had not started yet, as it climbs the course opening the gate. Beat 1 comes out at -41, against -45 in the report.
- **Same water, different wind.** A leader on the other side of the course may have had other wind. The BL holds; the reason may not.
- **Port downwind looked worse for us:** -261 BL against -96 on starboard, after the first beat is left out. Four races make most of it, and two races go the other way, so it is a question, not a habit.

## How to build it

**All six are built** (27 December). The record is `pieces.json` in each race folder, made by `coach/index.py`. The shift check was made stricter: the wind from half the fleet has to explain who gained in the other half, both ways round. The same three beats pass.

1. The chain and its checks, for every boat
2. The index, and proof that today's answers still come out, with every difference explained
3. The short report reads from them: turn names, arrows on the plot, gains by piece
4. Where the winners went, as a planning page
5. The filters
6. Shifts*, last

## Sources

- Ladder rungs and leverage: [Speed & Smarts](https://canadianboating.ca/speed-smarts/speed-smarts-ladder-rungs-part-2-wind-shifts/)
- Lining up by position: [Racelogic Circuit Tools](https://racelogic.support/02VBOX_Motorsport/Circuit_Tools/01_Circuit_Tools_-_Windows/Circuit_Tools_User_Guide/05_-_Circuit_Tools_Graph_Window)
- Cutting a track into named parts: [Semantic trajectories, Spaccapietra](https://cs.ulb.ac.be/conferences/er2011/media/spaccapietra_keynote_er2011.pdf)
- Parts that add up to the total: [Multiperiod arithmetic attribution](https://ideas.repec.org/a/taf/ufajxx/v60y2004i4p76-91.html)
- The old graph and index: `hayling-vpp/analyze-race-v2/plan/data-schemas-design-report.md`
