# Controlled offseason retention

I compared full carry-over with retaining 85% of each club's deviation from the league mean. Both runs use the Phase 3.1 replay, eight initial ratings of 1500, K=20, scale 400, zero home bonus and the same official-result and start-of-day rules. The full-retention forecasts match released legacy Elo on both sides of all 684 fixtures within 1e-12. All legacy evaluation metrics match Phase 3.1 within the same tolerance. I retain legacy Elo as the primary attendance expectation.

| Evaluation fixtures | N | Brier, full | Brier, 85% | Paired difference | Seasons improved / tied / worse |
|---|---:|---:|---:|---:|---:|
| All | 531 | .250142 | .248140 | −.002002 | 8 / 0 / 3 |
| Early | 140 | .250649 | .246077 | −.004572 | 8 / 0 / 3 |
| Later | 391 | .249960 | .248879 | −.001081 | 7 / 0 / 4 |

The difference is 85% minus full carry-over, averaged by fixture. Early means either club had fewer than three recorded fixtures that season before the playing date. The improvement was larger early. The pooled log loss fell from .694467 to .689609, while accuracy at the 0.5 threshold fell from 56.12% to 55.56%. The observed home-win rate was 56.69%. Mean home probabilities were 49.97% and 49.98%, leaving observed-minus-predicted gaps of 6.71 and 6.70 percentage points.

The 85% rule scored worse in 2016–17, 2021–22 and 2025–26. Its paired Brier difference was −.002517 on usual grounds (440 fixtures) and +.000491 elsewhere (91). It was −.002898 outside the pandemic seasons (411) and +.001068 during them (120). Season counts in each stratum use seasons represented there. These are descriptive differences in one league over eleven evaluation seasons. Shared teams, uneven stratum sizes and only two pandemic seasons limit generalization. This comparison alone cannot establish statistical significance or an optimal retention rate.

[Fixture probabilities](predictions.csv) cover all 548 scheduled evaluation fixtures. Read each probability from the named home team's perspective and use its complement for the visitors. Evaluation uses the 531 decisive regulation fixtures. [Metrics](metrics.csv) includes all eleven seasons, group counts, both sets of scores and season-level directions. The [transition table](transitions.csv) gives each franchise's close and opening rating for both runs at all 14 boundaries. The [figure](transitions.pdf) shows the across-club standard deviation at each close and opening. Each boundary was checked for a stable mean, franchise-specific shrinkage and subsequent uninterrupted within-season updates.

## Reproduction and environment

I used Python 3.11.9 with the pinned dependencies. After reproducing the fixed benchmarks, run `python -B scripts/phase_3_2.py`. The controlled-retention tests compare the full-retention forecasts with the released legacy probabilities and check transitions at every season boundary. Repeated runs produced byte-identical CSVs and the same transition figure. [Reproduction instructions](../../reproduction.md)
