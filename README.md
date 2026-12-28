# The Price of Loyalty

Does a win draw a bigger crowd to a club’s next home game if the win was unexpected? I studied this question in the men’s Big Bash League (BBL). I compared attendance after wins and losses at different pre-match win probabilities, using the home club’s immediately preceding fixture in the same season, wherever it played.

## Building the dataset

I collected 15 seasons of fixture records from 2011–12 to 2025–26. I extracted dates, teams, venues and attendance from saved Wikipedia season pages, reading both match summaries and attendance tables. After standardising club and ground names, I matched fixtures to Cricsheet results by date and team pair. I checked home designations against the fixture listings because scorecard order sometimes differed.

The panel contains **684 fixtures**, including 662 with Cricsheet IDs. I kept competing crowd figures in a ledger and checked eight disputed fixtures against organiser reports and cited event records. I accepted 679 attendance counts, including two documented closed-door zeros, and left five unknown gates blank. [Data audit](reports/data_quality_report_v2.md) · [Coverage](reports/feasibility_report.md)

For the **355-fixture primary sample**, I required a Cricsheet ID and positive attendance at a usual home ground in the regular season. I excluded the two pandemic seasons and venue-days shared with the women’s league. The preceding fixture had to have a win probability and a decisive result in regulation. The current result could be anything. That left 172 previous wins and 183 losses across eight clubs. [Sample rules](SAMPLE_DEFINITIONS.md)

## Estimating expectations

I chose legacy Elo in advance as a proxy for expectations. I froze ratings at the start of each playing date. If the club had played away, I subtracted the host’s win probability from one. I evaluated forecasts on 531 decisive fixtures across eleven held-out seasons. For each season, I trained ridge logistic models on earlier seasons, selected the penalty on the season immediately before the forecast and refitted using both samples.

The pooled Brier score fell from .250142 for legacy Elo to .248140 when I retained 85% of each club’s rating deviation between seasons. Lower scores are better. Candidate Elo, which also changed the update rate and home advantage, scored .245342. I kept legacy Elo for the attendance analysis. [Rating rules](FEATURE_ENGINEERING.md) · [Elo benchmarks](reports/phase_3_1/README.md) · [Offseason comparison](reports/phase_3_2/README.md)

Raw recent form improved training fit but hurt forward performance. Smoothed form lowered the pooled score from .247250 for Elo-only ridge to .247032, but improved forecasts in just four of eleven seasons. [Forecast comparisons](reports/phase_4_2/README.md)

## Attendance after wins and losses

I regressed log attendance on the previous win indicator, the prior win probability centred at .50 and their interaction. I included venue, season and visiting-club fixed effects and controlled for weekends, public holidays, rivalry, fixture spacing and season progression.

The interaction estimate was **0.406392**. Holding the controls fixed, the fitted win–loss gap in log attendance rose by .0406 for each ten-percentage-point increase in the prior win probability. The fitted geometric-mean attendance difference after a win versus a loss was **−4.87%** at 35%, **+1.11%** at 50% and **+7.47%** at 65%. Only 13 wins and 10 losses fell within 2.5 percentage points of 65%. [Attendance estimates](reports/phase_5/README.md)

With only eight home clubs, I enumerated all 256 sign patterns for a restricted wild cluster bootstrap. The two-sided **p-value was 0.078125** and the detected 95% confidence set was [−.07275, .83485]. The interaction remains inconclusive at 5%. Shared opponents and previous fixtures can link clubs. [Inference](reports/phase_6_1/README.md)

Rivalry mattered. Omitting it on the same 355 fixtures reduced the interaction to .00524. Using only the 325 non-derbies gave .46456 with a clustered standard error of .271130. On the 264 fixtures common to all forecasts, estimates ranged from .2455 to .6013, with all six descriptive intervals including zero. [Robustness checks](reports/phase_6_2/README.md)

These are conditional associations. Elo cannot tell me what supporters believed, and aggregate attendance cannot reveal individual loyalty, ticket timing or a causal response. My proposal and design record specify the interaction. The first relevant Git commit already contains estimates, so Git history alone cannot establish when I chose it. [Research plan](docs/research_plan.md) · [Design record](reports/phase_2_2_checkpoint.md)

## Reproduction and sources

The analysis and tests require the separately supplied verified BBL v2 archive. The [reproduction guide](reproduction.md) gives the setup, commands and checksums. [Data dictionary](DATA_DICTIONARY.md) · [Limitations](DATA_LIMITATIONS.md) · [Source notes](DATA_SOURCES.md)

I use [Cricsheet](https://cricsheet.org/) match data under the [Open Data Commons Attribution License 1.0](https://opendatacommons.org/licenses/by/1-0/) and retain the original [README](data/raw/cricsheet_README.txt) and [licence](data/raw/cricsheet_LICENSE.txt). I credit Wikipedia contributors through permanent revision links and retain the applicable [Wikimedia terms](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use) and [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) requirements. I used individual figures from Cricket Australia, WA Cricket, QSport, Austadiums and other publishers. The source notes document the evidence and reuse conditions.

## Author

Abhinav Agrawal
