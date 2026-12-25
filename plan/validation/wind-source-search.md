# T37 - Other wind sources for the Hayling races

Status: **desk search done 2026-12-25; nothing added to the analysis yet.** The owner asked for a deep search for wind sources beyond those already found.

Already held: five Solent stations every 5 minutes (Bramblemet, Cambermet, Chimet, Emsmet, Sotonmet) and two tide models.

## Found, and confirmed to cover race days

| Source | What it is | Detail | Use |
|---|---|---|---|
| Thorney Island, Met Office station 03872 | Measured, a few km inland of the course | Hourly, direction to 10 deg. All 144 hours of July 6-11 present on [Ogimet](https://www.ogimet.com/) | A sixth station near the course. Too coarse for shifts within a leg |
| Shoreham Airport, EGKA | Measured, about 45 km east | Hourly, with gaps, from the [Iowa archive](https://mesonet.agron.iastate.edu/request/download.phtml) | Shows wind arriving from the east. Weak evidence for the course |
| Southampton Airport, EGHI | Measured, inland | Hourly, same archive | Little use on the water |
| AROME HD, Meteo-France | Weather model, grid of about 1 to 2 km | Hourly through [Open-Meteo](https://open-meteo.com/en/docs/historical-forecast-api). Its 15-minute feed was empty for these dates; the coarser AROME has 15-minute values | **Best candidate for a wind map**, as a model and not a measurement |
| UKV 2 km, ICON-D2, two HARMONIE models | Weather models | Same service | Second opinions |
| [Class report, day 1](https://int505.org/blog/2026/07/07/day-1-report/) | Written by people who were there | Race 1 began in about 13 knots from the SSW, rising slightly, with only minor changes in direction. By the second race the wind had backed a few degrees and was 12 to 15 knots | Check on Race 1 |

## Which model came closest to Chimet

Hour nearest each race, nine races, against Chimet's average over that hour.

| Model | Speed, average miss | Direction, average miss |
|---|---:|---:|
| **AROME HD** | 1.5 kn | 10 deg |
| AROME | 1.6 kn | 13 deg |
| HARMONIE (Denmark) | 2.1 kn | 12 deg |
| UKV | 3.0 kn | 16 deg |
| ICON-D2 | 3.7 kn | 19 deg |
| HARMONIE (Netherlands) | 4.8 kn | 16 deg |
| ECMWF | 3.6 kn | 57 deg |

A 10 degree miss is bigger than the shifts we want to find. A model can show the broad pattern across the course, but **cannot say when a header reached the boat.** Nine hours at one place is a small test, and models may already have used nearby station readings.

## What it says about Race 1

- The class report's few degrees of backing by Race 2 is the same direction as the fleet's estimated slow drift to the left on leg 4. That is mild support, and it does not time the change to leg 4.
- Its "only minor changes in direction" agrees that Race 1 had no big shifts.
- Four of five stations still did not turn left on leg 4, so the leg 4 headers stay doubtful.

## Found, not confirmed

| Source | Why it could matter | What is needed |
|---|---|---|
| [Windguru station 418](https://www.windguru.cz/station/418), CBK, Hayling Island beach | **Probably the closest wind sensor to the course** | Ask the owner of the station for July 6-11. Old readings were not seen without their access |
| Hayling Island Sailing Club or the race committee | Committee boats usually log wind before each start | Ask the club for the race officer's wind log |
| [Coastal monitoring stations](https://coastalmonitoring.org/observations/): Sandown Pier, Worthing Pier, Lymington, Brighton | Measured every 10 minutes on open coast | 2026 files are listed for Sandown Pier, Worthing Pier and Brighton, behind a short form that asks who you are. Not downloaded, so July is not confirmed |
| Personal weather stations, such as EW1940 near Selsey | Nearby | Quality unknown; no July archive seen |
| Arun Platform | Offshore | Ruled out. No readings since December 2024 |
| Met Office MIDAS archive | Quality-checked Thorney Island record | Free account; 2026 data may not be published yet |

## The fleet itself

About 80 tracked boats are the only wind sensors on the course during the race. SAP Sailing Analytics, now [open source](https://github.com/SAP/sailing-analytics), estimates wind from boats' turns, and its [notes](https://www.sapsailing.com/release_notes_admin.html) treat that as a fallback with low confidence. Its method has not been studied or tested here.

## Suggested order

1. Ask the club for the race officer's wind log, and the kite school for station 418.
2. Add Thorney Island as a sixth station.
3. Use AROME HD only as labelled background, tested against the stations for every race.
4. Improve the fleet estimate (T11c). It is the only route to shifts within a leg.

None of this yet supports a hindsight "best possible route". The first two "best track" options need no wind map.
