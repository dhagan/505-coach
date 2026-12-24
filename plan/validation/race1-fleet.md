# Race 1 fleet inventory and published-results reconciliation — T06

Private engineering evidence. The source tracks remain in the authorized source repository; no GPS fixes, coordinates, individual timestamps, or original track files are committed to 505 Coach. Per-track inventory metadata is private and must not be copied to the public-safe dashboard.

## Evidence and versions

- Immutable legacy source: `dhagan/hayling-vpp` commit `dd70f52e3bc7a1ba9e2ed90172dd7fdf267b859c`, directory `tractrac/data/WC-Hayling-2026/race1-fleet/`. Manifest Git blob `2653baf9b80e6d7300ddcd60dee010c977c746c5`; independently verified manifest SHA-256 `69957983eb845aadaefeea58557eb92878a970289a46d7cf1410e75668c4e6d0`.
- Retrieved all 91 original compressed KMLs via authorized base64 repository access (2,144,308 compressed bytes total); independently verified each compressed Git blob SHA-1. All 91 decompressed content SHA-256 values agree with the manifest, all point counts agree, and every KML document identifies Hayling Worlds 2026 Race 1 with folder sail label agreeing with its manifest. No malformed or missing file in this manifest.
- The host club [2026 Open Event Results](https://www.hisc.co.uk/on-the-water/dinghy-sailing/2026-open-event-results/) and International 505 class [Final Wrap Up](https://int505.org/blog/2026/07/13/final-wrap-up/) both link the [event scoring table](https://www.sailwave.com/results/hisc/505ClassWorldChampionships.htm). It explicitly labels the results provisional as of 17:48 on July 11, 2026 (timezone not specified). It is the authoritative host-published version located, not an assertion that the formal provisional label has been removed. It contains 90 entries and 10 scored races; R1 has 85 numeric finish ranks (1–85), 4 DNF and 1 DNC.
- [Results CSV](../../data/reference/hayling-2026-results.csv) contains only factual sail identity, overall rank and R1 score (90 rows); SHA-256 `3bab0d161d9efc434b6af72c4eca8a6a0d25423a561ae803fdd7a3a48cb6d4df`. Parentheses mark scores discarded in the overall standings, not deleted Race 1 results. Coded penalties/non-finishes are not classified as numeric finish ranks.
- [Reviewed alias CSV](../../data/reference/hayling-2026-race1-reviewed-aliases.csv), SHA-256 `4eab14b4ccd7207ca658a819ae0c5abafc321bf3ad23d60df1d0a7e0c0544935`. Exact sail identity match is preferred. The following explicit mappings were verified by inspecting the KML folder label and both helm/crew names against the scoring table: SUI 9267 ↔ CHE 9267, BEL 9081 ↔ GER 9081, GER 9234 ↔ GBR 9234. No automatic numeric-sail-only matching. Tracker GBR 8583 has no scoring match by label or either crew name; retain as tracker-only, not a ranked competitor.

## Observed source quality

| Measure | Result |
|---|---:|
| Manifest files verified | 91 / 91 |
| Nonempty / empty tracks | 88 / 3 |
| Raw points | 159,308 |
| Accepted fixes | 155,842 |
| Rejected rows | 3,466 |
| Supported chronological edges | 155,544 |
| Unsupported edges | 210 (198 nonadjacent, 12 time threshold) |
| Tracks with timestamp reversals | 69 |
| Duplicate timestamp groups | 2,758 |
| Conflicting-position groups / invalid timestamps | 0 / 0 |
| Supported reverse-ordinal edges | 0 |
| Min / median / max accepted fixes per nonempty track | 600 / 1,787 / 1,788 |
| Max gaps in a single track | 12 |

The three verified empty tracks are GBR 8591, GBR 9261, and GER 9260. AUS 9257 has 628 original points and 600 accepted fixes; shorter support is not an inference that the boat stopped racing. A nonempty verified track is not proof of full race or leg coverage. Do not interpolate unsupported intervals or treat missing tracking as zero performance.

[Per-track inventory CSV](race1-fleet-inventory.csv) (91 rows) SHA-256 `7bcdbbd916b11421b7964dbc2c939dfbd474663a523f2ce12ae6faab51064ce9`. It preserves source identity, manifest and observed counts, state, supported/gap counts and verified source hashes, with blank quality fields for empty tracks (not fabricated zero measurements).

## Reconciliation and benchmarking

- 87 exact identities + 3 reviewed aliases = all 90 published entries reconciled. Of those, 87 tracks are nonempty and three empty. One additional nonempty tracker entry is not ranked.
- Overall top 15 fixed from published regatta standings: ranks 1–15 and all official members preserved. GER 9260 (overall 13th) has an empty KML; **14 of 15** are candidate comparisons. Do not replace it with overall rank 16.
- USA 9252 finished Race 1 15th, overall 21st according to the located scoring table. Race 1 finish cohort size is an outstanding owner decision. For a deliberately provisional Race 1 top-15 selection, all 15 tracks are nonempty, but 9252 is the subject and must not enter its own reference statistic: **14** candidate peers. The two memberships overlap on 10 boats (18 distinct comparison candidates across the two cohorts). Keep cohort aggregates separate.
- [Candidate reconciliation CSV](race1-cohort-candidate.csv) is the 90-row published results joined to inventory, with official membership flags, track state, source identity, subject exclusion and candidate status; SHA-256 `af1ca6ce015bb67fd8944323a4e2482ffdecaa03a8543b6369076f2974ef7738`. Its Race 1 cohort is explicitly provisional, not a persisted owner-approved choice.

| Race cohort size (candidate) | Eligible race comparison boats | Overlap with overall top 15 | Distinct comparison candidates, both cohorts |
|---:|---:|---:|---:|
| 10 | 10 | 7 | 17 |
| 15 | 14 | 10 | 18 |
| 20 | 19 | 12 | 21 |

Eligibility means at least one supported edge and not the subject, **not** matched leg, time, or conditions. Later stages must report effective support for each comparison and keep no-match values null.

## Reproduce privately

From repository root with the exact pinned original files and manifest placed under ignored `.private/fleet/`:

```sh
python -m coach.fleet_inventory .private/fleet/manifest.csv .private/fleet \
  --expected-document 'Event: 505 WORLD CHAMPIONSHIPS HAYLING ISLAND 2026, Race: Race 1' > .private/fleet_inventory.json
python -m coach.fleet_inventory .private/fleet/manifest.csv .private/fleet \
  --expected-document 'Event: 505 WORLD CHAMPIONSHIPS HAYLING ISLAND 2026, Race: Race 1' --csv > .private/fleet_inventory.csv
python -m coach.cohorts data/reference/hayling-2026-results.csv .private/fleet_inventory.json \
  --aliases data/reference/hayling-2026-race1-reviewed-aliases.csv --subject 'USA 9252' --race-size 15 \
  --results-source 'https://www.sailwave.com/results/hisc/505ClassWorldChampionships.htm' \
  --results-as-of '2026-07-11 17:48 (source label; zone unspecified)' --results-status provisional \
  --race-size-status provisional > .private/cohorts.json
# Add --csv to the same command and redirect to .private/cohorts.csv for the readable table.
python -m unittest discover -s tests -v
```

The JSON output binds hashes of inventory, results and reviewed aliases, source URL, displayed version and explicit status; CSV views remain derived from those verified artifacts. Missing or invalid track inputs remain explicit and cannot enter a comparison. Published ranks must be unique and complete for this source; ties or coded adjustments that prevent rank interpretation fail closed pending a reviewed extension.

## Tests and task status

- Code checkpoint `d0a7b6d13aa428c712eef681eff63de0c0b3a1cc` on `prototype/race1-validation`: local CPython 3.12.16 **18 tests in 0.012 s, OK**; [GitHub Actions run 51486856320](https://github.com/dhagan/505-coach/actions/runs/51486856320), checkout and logs verified, CPython 3.12.16 **18 tests in 0.015 s, OK**. Nine added fixtures cover exact-source integrity, empty/missing tracks, wrong race/sail/hash/count, manifest path safety and duplicate IDs, CSV privacy/missing distinctions, discarded and coded results, no replacement, subject exclusion, alias conflict and cohort-size constraints.
- **T06 inventory and published-results reconciliation verified**; task remains open only for owner race-cohort-size decision. Do not claim final scoring certification or full event analytics. T05 review/merge and T01 consolidated specification remain open; no merge to main or Pages publication.
- Next: decide Race 1 cohort size; then T07 evaluate representations on identical validated event inputs (initial storage benchmark may be independent of cohort size), T08 replay, T09 start/geometric validation, and downstream metrics.


## Configuration decision — 2026-12-23 (HST)
The earlier pending cohort-size decision is superseded by owner delegation to select sensible configurable defaults. Both overall and race-specific cohorts default to top 15 independently; subject and optional distinct individual reference are configurable. Real input validation reproduced the historical candidate membership, with 14 eligible peers for each default cohort, and tested 20/10 overrides. See [aggregate config validation](cohort-config-validation.json), `config/analysis-defaults.json` and `coach/config.py`; omit the historical `--race-size-status provisional` flag for the configured default. Explicit scoring-source provisional status is unchanged. T06 complete; event support and race acceptance remain downstream gates. Local regression suite: 24 tests passed at d011355. No main merge or publication.
