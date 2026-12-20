# The Price of Loyalty

I wanted to understand whether a home crowd responds differently to a win or a loss depending on how likely the club was to win in the first place. I use the men's Big Bash League (BBL) to study that question. For each home fixture, I look at its attendance and the outcome of the club's immediately preceding fixture in the same season, wherever that match was played.

## What I have studied so far

I constructed a fixture panel covering 2011–12 to 2025–26. It contains 684 fixtures, of which 679 have accepted attendance counts. The main analysis uses 355 regular-season home fixtures that meet the [S1 sample rules](SAMPLE_DEFINITIONS.md).

I reconstruct the probability of winning before each match using Elo. I keep the original Elo rule as the primary measure of expectations, then compare it with alternative rating rules and forward-trained logistic models. The latter are trained on earlier seasons and evaluated on subsequent seasons. The alternative probabilities can be matched to 264 of the 355 attendance observations. I use the same observations when comparing those alternatives.

In the attendance regression, I account for venue, season, visiting franchise, calendar effects, rivalry, the gap since the club's previous fixture and progress through the season. The coefficient of interest is the interaction between the previous result and its pre-match win probability.

| Prior win probability | Estimated attendance difference after a win versus a loss |
| --- | ---: |
| 35% | −4.87% |
| 50% | +1.11% |
| 65% | +7.47% |

These are fitted differences in conditional geometric-mean attendance, holding the included controls fixed. The estimated interaction is 0.4064; its preliminary 95% home-franchise-clustered interval runs from −0.00094 to 0.81373. The interval includes zero, so I treat the pattern as inconclusive. I have not established a causal effect of match surprises or measured the beliefs of individual fans.

The [research plan](docs/research_plan.md) explains the model, the [Phase 5 results](reports/phase_5/README.md) give the estimates and local probability support, and the [probability forecast comparison](reports/phase_4_2/README.md) records how the fitted models performed. Small-cluster inference and further robustness checks are the next research stage.

## Reproducing my results

This repository contains the code, tests, source manifests and selected results. I keep the mixed-source dataset and downloaded snapshots separately rather than redistribute them here. A fresh clone therefore needs the verified BBL research dataset v2.

1. Extract the original `data/raw/` and `data/processed/` directories from that archive at the project root. Keep the original file bytes and attribution notices.
2. Use Python 3.11 (the milestone was tested with 64-bit Python 3.11.9 on Windows) and create a virtual environment.
3. Run the following from the repository root, in order:

```sh
python -m pip install -r requirements.txt
python scripts/phase_2_2.py
python scripts/phase_3_1.py
python scripts/phase_3_2.py
python scripts/phase_4_1.py
python scripts/phase_4_2.py
python scripts/phase_5.py
python -m unittest discover -s tests -v
```

The processed [SHA-256 inventory](reports/release_checksums.csv) and [source inventory](data/processed/data_source_manifest.csv) identify the required release. The scripts regenerate the omitted fixture-level predictions and attendance exports under `reports/`. The full test suite also needs the raw snapshots. I recorded 36 passing tests at the Phase 5 milestone.

For an offline rebuild of both data releases, with the complete original archive and curl available, use:

```sh
python scripts/run_release.py --verify-repeat
```

This checks the preserved v1 master, regenerates the derived data and compares two builds against the pinned fingerprints. Omitting `--verify-repeat` runs one build. The optional `v2_sources.py` and `v2_weather.py` scripts collect missing external snapshots; new downloads may differ from the frozen release.

For historical replication, I retain `bbl_economics_dataset.csv` and its `analysis_eligible` flag; `python scripts/run_pipeline.py` rebuilds the original pipeline from the supplied snapshots. The revised main sample is defined by S1.

## Project files

| Path | What I keep there |
| --- | --- |
| [scripts/](scripts/) | Data collection, matching, validation, rating histories, forecast models and attendance regression |
| [tests/](tests/) | Checks of the data, chronological forecasts and econometric calculations |
| [docs/research_plan.md](docs/research_plan.md) | Research questions, specifications and inference plan |
| [reports/](reports/) | Checkpoints, results and figures |
| [DATA_SOURCES.md](DATA_SOURCES.md) | Original sources, attribution and access conditions |
| [DATA_DICTIONARY.md](DATA_DICTIONARY.md) | Variable definitions and units |
| [FEATURE_ENGINEERING.md](FEATURE_ENGINEERING.md) | Rating, form and other feature calculations |
| [FEATURE_AVAILABILITY.md](FEATURE_AVAILABILITY.md) | Information available at each forecast cutoff |
| [SAMPLE_DEFINITIONS.md](SAMPLE_DEFINITIONS.md) | Inclusion criteria and sensitivity samples |
| [DATA_LIMITATIONS.md](DATA_LIMITATIONS.md) | Missingness and limitations |
| [DATA_CHANGELOG.md](DATA_CHANGELOG.md) | Changes between the two releases |

The [feasibility report](reports/feasibility_report.md) and [v2 quality audit](reports/data_quality_report_v2.md) document coverage and exclusions. Some links in the data documentation point to files from the separate archive and will resolve after extraction.

## Data sources and attribution

I use match data from [Cricsheet](https://cricsheet.org/), under the [Open Data Commons Attribution License 1.0](https://opendatacommons.org/licenses/by/1-0/). I retain the original men's archive [README](data/raw/cricsheet_README.txt) and [licence](data/raw/cricsheet_LICENSE.txt), and credit Cricsheet in research outputs.

I also use Wikipedia season articles for fixture and attendance evidence. Adaptations of article content require attribution and the applicable share-alike terms; permanent revision links identify the source versions. See the [Wikimedia terms of use](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use) and [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

Where published numerical counts disagree, I retain the available evidence and document my selection in the attendance ledger and conflict table. Supplementary reports from Cricket Australia, WA Cricket, QSport, Austadiums and other publishers provide individual numerical facts, not permission to reproduce their articles, photographs or proprietary databases. The archived source files remain separate. Two examples of the source checks are Cricket Australia's [January 2026 attendance report](https://www.cricket.com.au/news/4427962/record-single-day-attendance-for-big-bash-leagues) and [January 2021 relocation notice](https://www.cricket.com.au/news/3309800). The full [source notes](DATA_SOURCES.md) include weather, holiday and location data and their respective conditions.

Attendance is not ticket sales or a count of distinct people across events. I preserve documented closed-door zeros, leave unknown attendance blank and flag shared admission. See the [data limitations](DATA_LIMITATIONS.md) before interpreting the estimates.
