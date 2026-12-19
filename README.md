# The Price of Loyalty

## Reproduce the Phase 5 milestone

The primary analysis relates attendance at a home fixture to the home club’s previous result and its legacy Elo win probability before that earlier fixture. The primary sample has 355 fixtures. The forward probability comparison uses 264 of those same fixtures. The [research plan](docs/research_plan.md) defines the estimand, and the [Phase 5 checkpoint](reports/phase_5/README.md) reports the fitted attendance contrasts and preliminary eight-franchise uncertainty estimates.

Start with the verified BBL research dataset v2. Extract its original `data/processed/` and `data/raw/` trees at the project root. The repository carries source manifests, attribution notices and research results. The separately supplied v2 archive provides the mixed-source fixture tables and snapshots. Run the commands below before testing a fresh checkout to regenerate the omitted fixture-level predictions and attendance exports. Links to those local files become available after extraction or regeneration. The probability and attendance scripts use the processed release. The full test suite also reads raw snapshots. The [processed checksums](reports/release_checksums.csv) and [source inventory](data/processed/data_source_manifest.csv) identify the required versions. The [source notes](DATA_SOURCES.md) document attribution and restrictions by input.

The milestone was tested with 64-bit Python 3.11.9 on Windows. In a Python 3.11 virtual environment, run these commands from the project root in order:

```shell
python -m pip install -r requirements.txt
python scripts/phase_2_2.py
python scripts/phase_3_1.py
python scripts/phase_3_2.py
python scripts/phase_4_1.py
python scripts/phase_4_2.py
python scripts/phase_5.py
python -m unittest discover -s tests -v
```

The scripts write checkpoint outputs under `reports/`. Phase 4.1 audits historical feature preparation. Phase 4.2 trains the chronological ridge models and exports home-oriented probabilities. Phase 5 joins each forecast to the current home club’s preceding fixture and complements it when that club previously played away. The instructions below cover rebuilding the separate dataset release from source snapshots.

## Current research release

Use the [v2 master](data/processed/bbl_economics_master_v2.csv), [primary sample](data/processed/bbl_primary_analysis_sample.csv) and [feasibility report](reports/feasibility_report.md) for the revised project. The tables below describing the first release remain available for replication.

With Python 3.11, curl and the dependencies in requirements.txt installed, run the complete pipeline from this directory:

```shell
python scripts/run_release.py --verify-repeat
```

This replays both releases, verifies the preserved v1 fingerprint, regenerates derived tables, checks two complete builds for byte-identical processed CSVs and runs the tests. The included raw files and preserved v1 master support offline reproduction. For a single build and fingerprint check, omit the repeat option. The optional source-collection scripts v2_sources.py and v2_weather.py populate missing external snapshots. Fresh live downloads can differ from this release.

The [source inventory](DATA_SOURCES.md), [feature definitions](FEATURE_ENGINEERING.md), [sample rules](SAMPLE_DEFINITIONS.md), [availability guide](FEATURE_AVAILABILITY.md), [limitations](DATA_LIMITATIONS.md) and [change history](DATA_CHANGELOG.md) document v2. The [quality audit](reports/data_quality_report_v2.md), [test report](reports/validation_test_report.md) and [SHA-256 inventory](reports/release_checksums.csv) accompany the release.

A reproducible Australian men's Big Bash League research panel for 2011–12 through 2025–26. Each row represents one fixture in the final season record. The [feasibility audit](reports/data_quality_report.md) distinguishes scheduled fixtures, Cricsheet records, accepted attendance and a conservative estimation sample.

## Use the data

Open [bbl_economics_dataset.csv](data/processed/bbl_economics_dataset.csv). Filter `analysis_eligible = 1` for the baseline lagged-demand sample. The [dictionary](DATA_DICTIONARY.md) defines timing, units and assumptions. A blank attendance is unknown or disputed. A documented closed gate is zero. Attendance measures spectators at a fixture, including some shared events. Do not sum shared gates as unique visitors.

## Reproduce

Python 3.11 and the curl command-line client are required. From the project root run the following commands in order.

```shell
python -m pip install -r requirements.txt
python scripts/run_pipeline.py
python -m unittest discover -s tests -v
```

The full run uses the files in `data/raw/` without internet access when the snapshots are present. The downloader retrieves missing archives and season pages. The source servers can revise live URLs. Retain the shipped files and SHA-256 manifest for exact replication. The small report-observations CSV contains sourced numerical facts from the supplementary investigation and is a versioned input. A fresh live collection can differ and should be audited before replacing the research release.

| Stage | Purpose |
| --- | --- |
| download_data.py | Cache two Cricsheet archives, 15 men's season pages and four overlapping women's season pages. Record source URLs and hashes. |
| extract_attendance.py | Read structured Wikipedia match templates, attendance tables and explicit closed gates. Extract season-specific nominal capacity and overlapping WBBL dates. |
| clean_data.py | Match final season fixtures to archive IDs by date and unordered teams. Standardize venues, designate sides, classify outcomes and shared dates. |
| merge_data.py | Retain every extracted gate in the ledger. Require agreement between matching observations, with one documented host-report adjudication. |
| feature_engineering.py | Traverse the full fixture inventory in date order, construct pre-match histories and label sample exclusions. |
| validate_data.py | Check unique IDs and joins, previous-match ordering, attendance provenance and arithmetic. Regenerate the audit and team-by-season distributions. |

## Audit trail

- [Attendance ledger](data/processed/attendance_ledger.csv) retains the count, match key, extraction method, original citation when available, and Wikipedia revision or publisher URL. A table and scorebox may repeat the same source.
- [Venue mapping](data/processed/venue_mapping.csv) lists observed source names and canonical grounds. Sponsor changes are merged, while Perth Stadium and the WACA, and Stadium Australia and Sydney Showground, are distinct venues.
- [Capacity evidence](data/processed/capacity_evidence.csv) records season, venue, nominal seats and source. No historical backfill from current capacity.
- [Source manifest](data/raw/manifest.json) identifies downloaded inputs. [Supplementary reports](data/raw/report_observations.csv) record individual numerical extracts. Intermediate matches, fixtures and disputed evidence can be inspected in `data/processed/`.
- [Attendance by team and season](data/processed/attendance_by_team_season.csv) includes all 120 club-season cells.

## Attribution and reuse

Match data by Cricsheet, used under the [Open Data Commons Attribution License 1.0](https://opendatacommons.org/licenses/by/1-0/). Keep the original archive notices and credit Cricsheet in public outputs. [Cricsheet licensing](https://cricsheet.org/licensing/).

Wikipedia contributors supplied the season articles. The CSVs adapt and combine match templates, fixture tables and venue names. Permanent revision links identify the articles and their contributor histories. Retain attribution and the applicable share-alike terms when redistributing adapted article content. [Wikimedia terms of use](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use) and [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

The work also uses individually attributed numerical facts from Cricket Australia, WA Cricket, QSport, Austadiums and contemporary reporting, listed with each observation. Many Wikipedia fixtures cite Austadiums. This project used the reusable season pages for bulk collection. It carries no separate permission to republish third-party reports, photos or a commercial crowd database. Source snapshots are research inputs. Consult the relevant publisher's terms before redistributing raw material.

Cricket Australia's January 2026 announcement identifies two different cities' gates on the same date. Both are verified separately in the tests. Its schedule notice also documents a closed stadium in January 2021. [2026 gates](https://www.cricket.com.au/news/4427962/record-single-day-attendance-for-big-bash-leagues) and [2021 relocation](https://www.cricket.com.au/news/3309800).

