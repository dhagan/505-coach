# Hayling VPP polars: the reference for our targets

A standing note for anyone, or any AI, working on section S6, polars and targets. Written 2026-12-25 from the owner's comments that day and from the Hayling VPP code and notes.

## What the owner said

- "I think these were pretty accurate. I was happy the way they were derived. There was a lot of work putting into getting the wind right."
- The tide-corrected cards are the better ones.
- The new target card must be at least as good as the old one.

So start from this method. Do not swap it for a simpler one, and do not change how the wind is found without asking the owner. A simpler version, with one wind direction for each leg, was tried in 505 Coach on 2026-12-25 and is being replaced.

## The cards

Copies are in [reference-cards](reference-cards): one for the event and one for each race, plus the event numbers as JSON. Race 6 has no targets. Derived figures only, no boat tracks.

They come from the private repo `dhagan/hayling-vpp`, tag `v1.1`, commit `0d64024`, folder `analyze-race-v2/data/vpp-diagrams/`. **"Current" in a file name means tidal current**, not latest. Files without that word are over the ground.

No PDF was found in that repo's history. The drawings are the reference.

### Event targets, through the water

| Wind | Upwind angle | Speed | VMG | Tack through | Downwind angle | Speed | VMG | Gybe through | Races |
|---|---|---|---|---|---|---|---|---|---|
| 9 kn | 45° | 6.2 | 4.4 | 90° | 159° | 7.5 | 7.0 | 42° | 2, 3, 5, 7, 8 |
| 12 kn | 46° | 6.8 | 4.7 | 92° | 158° | 9.1 | 8.4 | 45° | 2, 3, 4, 5, 7, 8, 9, 10 |
| 15 kn | 48° | 7.1 | 4.8 | 95° | 163° | 11.0 | 10.5 | 34° | 1, 2, 3, 4, 8, 9, 10 |
| 18 kn | 48° | 7.9 | 5.3 | 97° | 147° | 14.1 | 11.8 | 66° | 1, 2 |

Speeds and VMG are in knots, the average of port and starboard. The upwind angles are the lead boats' average.

## How they were made

1. **Tide first.** A tidal model (Copernicus, 1.5 km) is taken off every GPS track, which gives speed and course through the water.
2. **Wind direction from the fleet.** Every two minutes, take the middle course of the boats on each tack. The wind is halfway between them, found from the tide-corrected courses. A window needs 30 track steps and 5 boats on each tack.
3. **Chimet is only the backup for direction.** Its direction runs 5 to 12 degrees off the wind the fleet sails in. Wind speed always comes from Chimet, because nothing on the course measures it.
4. **Wind bands** are centred on 9, 12, 15 and 18 knots, 1.5 knots either side.
5. **Speed** is each top-10 finisher's 90th percentile, then the average of those boats.
6. **One smooth curve** for each band, tack and point of sail, drawn only where there is data. Each boat in each race is compared only with itself, so the curve shows what angle does to speed, not which boats sailed each angle.
7. **Upwind angle** is searched between 45 and 55 degrees. Where the curve disagrees with the lead boats' own average by more than 2 degrees, the lead boats win. Those are marked L on the card.
8. **Downwind angle** is the best VMG on the curve.
9. **Port and starboard are kept apart**, so tide and wind errors show up as a gap between them.

## Known limits

- **18 knots is provisional.** It rests on Races 1 and 2 only, sailed on one day.
- **The upwind curve is too flat** to find the best angle by itself, so the upwind trade-offs are not proven.
- **Chimet is on shore**, so the wind on the course may have been a few knots different.
- **Little reaching data**, from about 60 to 125 degrees.
- **Downwind figures through the water** are flagged as low confidence in the old handoff.
- **Race 2** got a bigger port and starboard gap upwind after the tide correction, not a smaller one.
- Sailor's knowledge, from the old notes: in 15 knots and up, the best upwind angle is nearer 50 degrees than 45.

## Rules for 505 Coach

- Reproduce these cards first, field by field, and list every difference. Never tune the code to force a match.
- Say "through the water, tide model removed" on the card. The rest of the debrief is over the ground, so never mix the two in one comparison.
- Gains and losses against a target are in boat lengths.

## Still open for the owner

- The cards use the top 10 finishers. The specification says the leaders are the top 15 in the race and the top 15 overall. The top 10 stays as the headline until the owner decides.
- The two-minute fleet wind may also be better than the shore stations for headers and lifts. Not tested yet.

## Where to look in Hayling VPP

All under `analyze-race-v2/`.

| What | File |
|---|---|
| Fleet wind every two minutes | `race_pipeline/fleet_wind.py` |
| Which wind is used when | `race_pipeline/wind_direction.py` |
| Taking the tide off | `race_pipeline/fleet_current.py` |
| Target speeds and angles | `race_pipeline/fleet_target_polar.py` |
| Fitted curves | `race_pipeline/polar_fit.py` |
| Card | `race_pipeline/target_card.py`, `cli/draw_fleet_polar.py` |
| Notes and caveats | `plan/polar-notes.md` |
| Lifts and headers | `race_pipeline/lifts_headers.py` |
