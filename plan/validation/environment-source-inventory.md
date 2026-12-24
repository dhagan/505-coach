# T11a/T11b — environmental source inventory and adapter validation

## Verified available historical station wind
Source repository `dhagan/hayling-vpp`, pinned commit `dd70f52e3bc7a1ba9e2ed90172dd7fdf267b859c`, manifest `tractrac/data/WC-Hayling-2026/weather/solentmet-manifest-2026-07-06_to_2026-07-12.csv`. Retrieved all 35 station-day CSVs on July 6–12 inclusive. All 35 exact Git blob SHA-1 values verified. Original manifest SHA-256 mismatches were explained, not ignored: replacing committed LF with CRLF reproduces the original download SHA-256 exactly for all 35 files. All 35 row counts agree with manifest.

| Station | Files | Rows | Numeric valid WSPD, WD, GST | Invalid/missing wind triple |
|---|---:|---:|---:|---:|
| Bramblemet | 7 | 1822 | 1808 | 14 |
| Cambermet | 7 | 2016 | 2016 | 0 |
| Chimet | 7 | 2016 | 2016 | 0 |
| Emsmet | 7 | 2016 | 2016 | 0 |
| Sotonmet | 7 | 1813 | 1813 | 0 |
| Total | 35 | 9683 | 9669 | 14 |

Nominal five-minute cadence; 397 fewer rows than the complete 5 × 7 × 288 grid (assess individual timestamps before using coverage). Fourteen Bramblemet rows have zero speed/gust and blank direction; cannot be a directed wind sample. Legacy documented July dates are local British Summer Time (UTC+01:00), so observed aggregate coverage is July 5 23:00 through July 12 22:55 UTC. Legacy convention: WSPD/GST in knots, WD true wind-from degrees. Confirm each station metadata before adapter acceptance; no on-course wind-field claim. Chimet is actually on offshore West Pole Beacon, not a shore station; provider locates it at 50°45.45′N 0°56.59′W (https://www.chimet.co.uk/about.aspx). Spatial representativeness remains uncertain. The CSV DEPTH/SURGE fields are not horizontal tidal-current velocity.

## Recovered and verified modeled current

Owner confirmed the existing data; found it on legacy branch `analyze-race-v2-fleet-viewer`. At owner's explicit authorization Hayling VPP [PR #3](https://github.com/dhagan/hayling-vpp/pull/3) merged the nine commits into main, pinned merge commit `045bb1ce166512aa79f2e6244778df583aecccc0`. All changed files were confined to analyze-race-v2; its pre-existing unrelated stale course-control test failure was acknowledged by the owner. This is not a merge of 505 Coach.

| Relative source file under analyze-race-v2/data/current/ | Bytes | Git blob SHA-1 | SHA-256 |
|---|---:|---|---|
| current-2026-12-08T075518Z.json | 491754 | 0067d876ded2a4afa3a0b0b8d9150071dfd66bee | cb21a1c59e672792cdace7c09729d6eaecd8329e28b871533daae23e1add365f |
| current-2026-12-08T082148Z.json | 1356425 | f8c3df6f28135c34102f0038b2fcdf1f1f64ea61 | af547358a2d129f249b63291a1a888ce596e1344ffa5469d61ad2a76b11c03c3 |
| raw/copernicus-nws-1.5km-15min.nc | 305552 | 97661867d4239730466208a62c6beea5bdc89fdf | 605dc2dbbb6a2f6f6d2cc63c41cde79b01fe3b160f2a94f20db45fa0abb45e55 |
| raw/open-meteo-15min.json | 377275 | 986414b9c3f986ac12c8424a0e3a1646feb00e88 | 8423fd2821b5904f36771846de357b6f72f34194ed8cc9c44b22a7e4f0429670 |
| raw/open-meteo-hourly.json | 100731 | c7640ce23ffc73e66b4ea7081de4a83946ecd89f | 36c6ca9045e64c71366022d94a5784c8d10b481c69b8e1ada99743dd9b00ed25 |

All five exact Git blob hashes reproduced locally. Copernicus JSON: NWSHELF_ANALYSISFORECAST_PHY_004_013, Met Office AMM15 1.5 km surface modeled current, dataset cmems_mod_nws_phy-cur_anfc_1.5km-2D_PT15M-i, uo/vo converted to knots and true degrees TO. 91 cells × 192 timestamps, 17,472 unique numeric samples, July 6–11 10:00–17:45 UTC each day; 50.68919 to 50.81081 N, 1.09091 to 0.75758 W; 0–2.384 kn. No overnight or July 12 coverage. Open-Meteo global Copernicus 1/12° model: 8 cells × 576 times, 4,608 unique numeric samples, continuous 15-minute July 6 00:00 through July 11 23:45 UTC; 50.708336–50.791664 N, 1.0416565–0.7916565 W; 0–2.43 kn. Original 15-minute raw Open-Meteo response contains repeated grid locations; all 13,824 raw response rows match the corresponding 4,608 normalized unique values (speed conversion error at most 0.000195 kn, direction identical). Copernicus raw NetCDF bytes verified, but independent raw array decoding/round-trip is pending; NetCDF/HDF Python libraries not installed. The saved JSON is explicitly a model-derived source, not observed current. Legacy reports AMM15 improved mean upwind tack VMG symmetry while Open-Meteo overcorrected; these are candidate results, not independently reproduced by Coach. No model correction selected yet.

## Station metadata caveats

Provider location pages verified: [Bramblemet](https://www.bramblemet.co.uk/about.aspx), [Cambermet](https://www.cambermet.co.uk/about.aspx), [Chimet](https://www.chimet.co.uk/about.aspx), [Sotonmet](https://www.sotonmet.co.uk/about.aspx). [Emsmet technical notes](https://emsmet.co.uk/tech.aspx) state a latitude inconsistent with the named Emsworth channel; location remains explicitly unknown rather than silently correcting it. Source offset +60 minutes follows the existing July local-time documentation and is an explicit input; independent archive-clock confirmation is pending. These reports are station context, not a measured wind field on the course.

## T11b independent normalization — implemented, locally and CI verified

Code checkpoint `6f60d5d34d596ce56a748952685efe223af95c43`. [Pinned input manifest](../../config/hayling-environment-sources.json), [independent adapter](../../coach/environment.py), [batch command](../../coach/environment_batch.py), [tests](../../tests/test_environment.py). No legacy analysis code copied. Distinct versioned measured wind/model current artifacts; source hashes and ordinals, UTC, speeds in knots, explicit FROM vs TO convention and east/north vectors in m/s. Missing wind vector remains null with reason and original time; no interpolation, extrapolation, or on-course current correction. Four station positions documented; Emsmet unknown. No raw data or credentials committed.

Prepare a private directory with the explicitly named 37 files from the manifest and run:
```
python -m coach.environment_batch config/hayling-environment-sources.json .private/environment-inputs .private/environment-normalized
```
Actual private run on all 37 original inputs: 35 station files, 9,683 reports, 9,669 supported vectors; 2 modeled current sources, 22,080 supported model vectors. Repeated batch in a separate directory; all 37 normalized artifacts and summary reproduced byte-for-byte. Full suite 51 tests in 1.646 s locally, OK, and [GitHub Actions 51597099467](https://github.com/dhagan/505-coach/actions/runs/51597099467) 51 tests in 0.520 s, OK. CI used fixture tests, not private environmental input files. T11a data recovery resolved; remaining metadata verification and raw NetCDF decoding outstanding. T11b source normalization verified; race-time/location alignment and current sampling uncertainty still must be tested before full integration. T11c wind inference, T11d current sensitivity and T10 reviewed leg/event evidence are open.
