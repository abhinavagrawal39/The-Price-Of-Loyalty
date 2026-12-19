# Logistic feature and solver checkpoint

I prepared three designs for the prespecified ridge comparison. All 684 fixture rows reproduced the released legacy Elo gap and both clubs' five-game score strings, counts and means from the start-of-day history replay. The feature availability manifest lists all seven source columns as pre-fixture forecast inputs. The vectors contain only the columns below.

| Design | Predictors in solver order |
|---|---|
| Elo only | home_elo_difference_legacy |
| Elo plus raw form | home_elo_difference_legacy, form_mean_difference, form_count_difference |
| Elo plus smoothed form | home_elo_difference_legacy, smoothed_form_difference |

Each difference is home minus away. For each side I read form5_scores, form5_n and form5_mean with the corresponding home_ or away_ prefix. I verify the complete oldest-first score sequence, its length, mean and missingness before deriving features. The window covers up to five preceding completed fixtures within the season. Official winners, including super-over winners, receive one and losers zero. An unresolved tie scores one half. Nondecisions supply no completed score. All recorded fixtures enter the chronological replay. Eligibility for logistic training or scoring separately requires a winner and a decisive regulation result.

There are 63 empty home windows and 62 empty away windows. I assign a raw mean of 0.5 only at count zero and retain the count difference. Equal counts yield zero difference both for two empty and two full histories. Smoothed form uses (score sum + 1.5)/(count + 3) separately for each club. This gives 0.5 for an empty window and shrinks shorter histories more strongly.

## Chronological design

The manifest matches all eleven accepted expanding folds, including warm-up and unused future roles. Training starts in 2013–14 after two history-only seasons. Validation always uses the preceding season. The last two columns distinguish the complete prediction population from the decisive subset.

| Evaluation season | Training | Validation | Evaluation fixtures | Scorable |
|---|---:|---:|---:|---:|
| 2015–16 | 33 | 33 | 35 | 35 |
| 2016–17 | 66 | 35 | 35 | 34 |
| 2017–18 | 101 | 34 | 43 | 43 |
| 2018–19 | 135 | 43 | 59 | 58 |
| 2019–20 | 178 | 58 | 61 | 58 |
| 2020–21 | 236 | 58 | 61 | 60 |
| 2021–22 | 294 | 60 | 61 | 60 |
| 2022–23 | 354 | 60 | 61 | 60 |
| 2023–24 | 414 | 60 | 44 | 39 |
| 2024–25 | 474 | 39 | 44 | 41 |
| 2025–26 | 513 | 41 | 44 | 43 |

All 548 evaluation fixture identities match the benchmark forecasts. The 531 scoring rows are distinct. I fit the scaler on training rows and freeze it for validation. The refit path creates a fresh scaler from training plus validation and applies it to evaluation fixtures. Features use population SD. A fitting-set constant is flagged, assigned a safe divisor of one, and mapped to zero throughout that split. Across the 11 training and 11 refit sets no design had a constant column. Including the intercept, ranks were 2, 4 and 3 respectively for Elo, raw and smoothed. The first training set still contains just 33 fixtures.

## Solver and verification

For logit z = intercept + x times slopes and label y in {0,1}, I minimize mean logaddexp(0, (1−2y)z) plus half lambda times the squared slope norm. The analytical gradient uses the signed logistic residual, with lambda times the slopes added only to their gradient. Home and away probabilities use expit(z) and expit(−z) on the same fixture. I preserve lambda in {0.001, 0.01, 0.1, 1} for future chronological validation.

BFGS starts all coefficients at zero, uses an infinity-norm gradient tolerance of 1e−8 and allows 500 iterations. Acceptance requires optimizer success, finite coefficients and objective, and a recomputed gradient norm within tolerance. A synthetic intercept-only sample with three home wins in four trials recovered intercept 1.09861228 and probability 0.75 in six iterations (gradient norm 1.81e−9). A separated four-row example at lambda 0.01 produced finite slope 2.90233927 in ten iterations (6.64e−13). An intentional zero-iteration run raised an error. Tests also cover central finite differences, extreme logits, intercept exclusion, forecast orientation, frozen scaling, chronological masks and invariance to current and future results.

I installed only SciPy 1.17.1 after the wheel compatibility check confirmed Python 3.11 and NumPy 1.26.4 or newer below 2.7. The local environment retains Python 3.11.9, NumPy 2.4.6 and Matplotlib 3.10.7. pip check passed. The retention transition checker now reads K from each configuration. Its temporary-directory integration test independently recomputes metrics and partitions from fixture-level outcomes and predictions and compares the reproduced exports with the accepted artifacts.

From the root, run the following with .venv-verify/Scripts/python.exe:

~~~text
-B scripts/phase_4_1.py
-B -m unittest discover -s tests -v
-I -m pip check
~~~

All 32 tests passed. SHA-256 verification matched all 131 original data files and all 11 prior Phase 3.1/3.2 checkpoint files. The audit prepares designs and checks rank. Solver fits in this checkpoint use synthetic data only. Forecast performance, penalty selection and convergence on actual BBL fits remain for the next checkpoint.
