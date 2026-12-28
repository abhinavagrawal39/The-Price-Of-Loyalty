# The Price of Loyalty

I wanted to understand whether a home crowd responds differently to a win or a loss depending on how likely the club was to win in the first place. I use the men's Big Bash League (BBL) to study that question. For each home fixture, I look at its attendance and the outcome of the club's immediately preceding fixture in the same season, wherever that match was played.

## Fixtures and expectations

I matched fixture records and published gates across 15 seasons, from 2011–12 to 2025–26. Of 684 fixtures, 679 have accepted attendance counts. My primary sample contains 355 regular-season home gates at usual grounds across eight franchises. I exclude the two pandemic seasons, shared venue-days and fixtures without a decisive previous regulation result. The current match can have any result. [Sample definitions](SAMPLE_DEFINITIONS.md) · [Coverage and exclusions](reports/feasibility_report.md)

I use legacy Elo as a proxy for the expectation before the previous fixture. I freeze ratings at the start of each playing date and take the probability from the current home club’s perspective, including when it played away last time. I compared alternative forecasts on 531 decisive fixtures from 548 fixtures in eleven held-out seasons. For the ridge logistic models I trained on earlier seasons, selected the penalty on the preceding season and refitted before forecasting.

Lower Brier scores indicate more accurate probabilities. Keeping 85% of each club’s rating deviation across seasons improved the pooled score from .250142 to .248140 with the other Elo settings fixed. Adding smoothed recent form to Elo-only ridge improved its score from .247250 to .247032, but helped in only four seasons. Raw form improved training fit and worsened forward performance. Even smoothed ridge assigned 492 of 531 games probabilities between .40 and .60, with a mean forecast of .502 against an observed home-win rate of .553 in that bin. Candidate Elo scored .245342 on the same fixtures. I retained the predetermined legacy measure for the attendance analysis. [Fixed benchmarks](reports/phase_3_1/README.md) · [Retention comparison](reports/phase_3_2/README.md) · [Forward scores and calibration](reports/phase_4_2/README.md)

## Attendance after a win or a loss

I regress natural log attendance on the previous win indicator, the prior win probability centered at .50, and their interaction. I include venue, season and visiting-franchise fixed effects and control for weekends, public holidays, local rivalry, fixture spacing and season progression. The interaction estimate is **0.406392**. At common controls, the fitted win–loss difference in log attendance rises by .0406 when the prior win probability rises by ten percentage points. [Attendance estimates](reports/phase_5/README.md)

| Prior win probability | Fitted geometric-mean attendance difference after a win versus a loss |
| --- | ---: |
| 35% | −4.87% |
| 50% | +1.11% |
| 65% | +7.47% |

Only 13 prior wins and 10 losses lie within .025 of the .65 contrast. With eight home franchises I enumerated all 256 franchise sign patterns in the restricted wild cluster bootstrap. Twenty were at least as extreme as the observed statistic at zero (p = .078125). The detected 95% confidence set was [−.07275, .83485]. The interaction is inconclusive at 5%, and shared opponents and previous fixtures can link the clusters. [Inference and influence](reports/phase_6_1/README.md)

Local derbies drew an average of 34,450 spectators against 20,781 at other fixtures. Omitting rivalry on the same 355 gates reduced the interaction to .00524. Restricting the sample to the 325 non-derbies gave .46456 with a franchise-clustered standard error of .271130. Expectations also matter for the magnitude. On the 264 fixtures covered by all forecasts, the interaction ranged from .2455 with smoothed ridge to .6013 with 85% Elo retention. All six common-sample descriptive intervals included zero. These conditional associations cannot identify individual loyalty, spectator beliefs or when people bought their tickets. [Robustness comparisons and derby diagnostics](reports/phase_6_2/README.md)

My proposal and research records specify the interaction. The first relevant Git commit already contains attendance estimates, so the history cannot independently establish when I chose the specification. [Research plan](docs/research_plan.md) · [Pre-estimation design record](reports/phase_2_2_checkpoint.md)

## Reproducing my results

Extract the separately supplied verified BBL v2 archive at the project root, preserving its original `data/raw/` and `data/processed/` trees. The repository retains the [processed fingerprints](reports/release_checksums.csv), [raw inventory](data/processed/data_source_manifest.csv) and attribution notices. A fresh checkout requires those archived files.

I used 64-bit Python 3.11.9 on Windows. In an activated Python 3.11 environment, run these commands from the project root in PowerShell. The full test suite reads fixture exports produced by the preceding commands.

~~~powershell
python -m pip install -r requirements.txt
$env:OPENBLAS_NUM_THREADS = '1'
python -m pip check
python -B scripts/phase_2_2.py
python -B scripts/phase_3_1.py
python -B scripts/phase_3_2.py
python -B scripts/phase_4_1.py
python -B scripts/phase_4_2.py
python -B scripts/phase_5.py
python -B scripts/phase_6_1.py
python -B scripts/phase_6_2.py
python -B -m unittest discover -s tests -v
~~~

One OpenBLAS thread is my numerical reproduction convention. These commands regenerate the ignored fixture-level predictions, attendance datasets, matching audit, residuals and Phase 6.2 calendar audit. With the complete original archive and curl available, the optional offline data rebuild is `python -B scripts/run_release.py --verify-repeat`. It checks the preserved v1 master, rebuilds the processed CSVs twice, compares their fingerprints and runs the dataset tests. Run the sequence above for downstream outputs and full integration verification. For historical replication, `python scripts/run_pipeline.py` rebuilds v1, whose original sample uses `analysis_eligible`. S1 defines the revised primary sample.

## Project files

| Path | What I keep there |
| --- | --- |
| [scripts/](scripts/) | Data collection, matching, validation, rating histories, forecast models and attendance regression |
| [tests/](tests/) | Checks of the data, chronological forecasts and econometric calculations |
| [docs/research_plan.md](docs/research_plan.md) | Research questions, specifications and inference plan |
| [reports/](reports/) | Statistical tables, figures and supporting analyses |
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
