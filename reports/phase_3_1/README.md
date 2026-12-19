# Fixed probability benchmarks

I retain legacy Elo for the attendance analysis. Candidate Elo had the lowest pooled Brier score on the 531 decisive fixtures (0.245342), followed by expanding home frequency (0.247857), equal chances (0.250000) and legacy Elo (0.250142). Candidate improved on legacy in six seasons and worsened in five. This is a descriptive forecast comparison. K, the home bonus and offseason retention all differ between the two Elo series.

## Files and conventions

- **folds.csv** contains the season role for every fold. Folds 6–11 correspond to released folds 1–6. All 90 season roles match after that ID translation. Two warm-up seasons precede expanding training, one validation season and one evaluation season. These fixed rules need no parameter fitting.
- **predictions.csv** contains home-win probabilities for all 548 fixtures in the evaluation seasons, including the 17 subsequently ineligible for scoring. The away probability is one minus the stored value. Join match_id to the released master for the outcome. I score a home win as one, an away win as zero, and require an official winner with regulation_tie different from one. Emitting predictions before this filter preserves their use on dates where the result was unknown.
- **metrics.csv** gives fixture-weighted pooled scores, each season and each stratum. Smaller Brier and log loss are better. Accuracy predicts a home win at p ≥ 0.5. This means the equal benchmark's accuracy equals the observed home-win rate. Calibration-in-the-large is reported on the probability scale as observed minus mean forecast. A positive gap indicates underprediction.
- **paired.csv** reports the mean within-fixture difference in squared error, comparison minus reference, for all six pairs. Negative values favour the comparison model. The pooled rows also count evaluation seasons improved, tied and worsened.
- **calibration.csv** uses width-0.2 bins closed on the left, with 1 included in the final bin. Empty bins have count zero and blank rates. Each Elo series has just one observation in its highest bin, and none below 0.2. All equal and frequency forecasts lie in the middle bin.

I used every preceding local fixture date for the expanding frequency, (prior decisive home wins + 1)/(prior decisive fixtures + 2). For all 684 fixtures I checked the released Elo probabilities on both team sides and the underlying pre-match ratings against a separate replay. Both start at 1500 with scale 400. Legacy uses K=20 and full carry-over. Candidate uses K=24, a 35-point usual-home bonus and 0.85 offseason retention around the league mean. Official super-over results update Elo, unresolved ties score half, and nondecisions leave ratings unchanged. All same-day forecasts precede all same-day updates. The scoring step uses the verified released probabilities.

Early fixtures have either club below three previously recorded in-season fixtures. Candidate minus legacy Brier was −0.010807 early (140 fixtures) and −0.002649 later (391). It was −0.005388 on usual grounds (440), −0.001960 elsewhere (91), −0.006447 in pandemic seasons (120) and −0.004319 in other seasons (411). These overlapping comparisons do not identify an effect of any individual Elo setting. For candidate forecasts in [0.2,0.4), the mean prediction was 0.355 and the observed rate was 0.520 (50 games). In [0.6,0.8) those values were 0.658 and 0.590 (156 games). A smaller overall calibration gap can coexist with substantial bin-level differences.

## Reproduction

~~~powershell
.\.venv-verify\Scripts\python.exe -B scripts/phase_3_1.py
.\.venv-verify\Scripts\python.exe -B -m unittest discover -s tests -v
~~~

The benchmark run replayed 684 fixtures and scored 531 across 11 evaluation seasons. All 21 tests passed. A separate PowerShell inventory comparison using Import-Csv and Get-FileHash verified every SHA-256 entry in the raw source manifest and processed release inventory against the exact set of files under data (98 raw and 33 processed). No additional dependencies were required.
