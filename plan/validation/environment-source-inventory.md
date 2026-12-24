# T11a — environmental source inventory (partial)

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

## Previously downloaded current
Owner confirmed this already exists from a site other than Windy and that an API token had been used. A Copernicus Marine Service signup was found around the time of the work, so Copernicus is a candidate provider, not yet confirmed. The data file/path, model, depth, time resolution, variables, coverage and hashes are not verified. Legacy code/commit searches and accessible saved-file and workspace searches found references but not a usable current dataset; code search does not exhaustively index binaries or ignored files. Do not redownload while the original exists, do not request a token for local data, and do not expose credentials. Ask for exact saved location, then inspect/validate the original. Current adapter remains pending.

T11a is partial; station data inventory verified, current location unresolved, no environmental calculations promoted to production. No raw weather/tracks committed. T11b station adapter may proceed independently; current-sensitive metrics must remain null/unavailable without supported current. 
