# Forward evaluation of ridge logistic probabilities

I generated home-win forecasts for all 548 fixtures in the eleven evaluation seasons. Among the seven Phase 4.2 comparators, smoothed ridge had the lowest pooled Brier score (.247032). Released candidate Elo scored .245342 on the same 531 decisive fixtures in Phase 3.1. Adding smoothed form to Elo-only ridge improved four of eleven seasons. I retain legacy Elo as the predetermined primary attendance expectation.

| Forecast | Brier | Log loss | Accuracy | Observed minus forecast, pp |
|---|---:|---:|---:|---:|
| Equal chances | .250000 | .693147 | 56.69% | 6.69 |
| Expanding home frequency | .247857 | .688856 | 55.37% | 5.77 |
| Legacy Elo | .250142 | .694467 | 56.12% | 6.71 |
| Elo with 85% retention, controlled settings | .248140 | .689609 | 55.56% | 6.70 |
| Ridge, Elo only | .247250 | .687605 | 52.35% | 5.77 |
| Ridge, Elo plus raw form | .248101 | .689273 | 52.92% | 5.79 |
| Ridge, Elo plus smoothed form | .247032 | .687114 | 52.17% | 5.74 |

The home-win rate was 56.69%. At the fixed threshold of 0.5, the equal benchmark always predicts home. Smoothed ridge improved pooled Brier by 0.000218 against Elo-only ridge, 0.000825 against expanding frequency, and 0.003110 against legacy Elo. Its accuracy was lower than each. In the dominant [0.4,0.6) calibration bin, its mean forecast was 0.502 and the observed rate was 0.553 (492 games). The adjacent lower and upper bins had only 7 and 32 games. Both extreme bins were empty. I give bin counts alongside the reliability curves because proportions from sparse bins can be misleading.

## Where the pooled result changes

| Group | Fixtures | Expanding frequency | Legacy Elo | 85% Elo | Ridge Elo | Ridge raw | Ridge smoothed |
|---|---:|---:|---:|---:|---:|---:|---:|
| Early | 140 | .24673 | .25065 | .24608 | .24108 | .24179 | .24031 |
| Later | 391 | .24826 | .24996 | .24888 | .24946 | .25036 | .24944 |
| Folds 1–5 | 228 | .25125 | .26207 | .25789 | .25652 | .25552 | .25571 |
| Folds 6–11 | 303 | .24530 | .24117 | .24080 | .24028 | .24252 | .24050 |
| Usual ground | 440 | .24782 | .25229 | .24978 | .24752 | .24823 | .24724 |
| Other ground | 91 | .24803 | .23974 | .24023 | .24593 | .24745 | .24602 |
| Pandemic seasons | 120 | .24784 | .23958 | .24065 | .24540 | .25045 | .24577 |
| Other seasons | 411 | .24786 | .25323 | .25033 | .24779 | .24742 | .24740 |

Entries are fixture-weighted Brier scores. Early means either side had fewer than three previously recorded fixtures that season. Smoothed ridge's advantage over expanding frequency was concentrated early; expanding frequency did better later. All three ridge designs trailed equal chances in folds 1–5. The groups overlap and share teams. These differences are descriptive.

## Regularisation and solver checks

I used the prespecified minimum validation Brier rule, with the stronger penalty winning exact ties. In each fold I fitted the scaler and all four candidate models on eligible training rows only. I then fitted a fresh scaler and the chosen model on training plus validation, froze both, and predicted all fixtures in the next season. Each model used the same set of evaluation IDs in the original chronological order. The 17 fixtures lacking a decisive regulation result still have forecasts. The first fold had only 33 training and 33 validation results.

| Design | Folds selecting .001 / .01 / .1 / 1 | Range of standardized post-refit slopes |
|---|---|---|
| Elo only | 5 / 0 / 0 / 6 | Elo gap .020 to .291 |
| Raw form | 3 / 0 / 2 / 6 | Elo .020 to .268, form mean .003 to .062, count difference −.068 to .053 |
| Smoothed form | 4 / 0 / 1 / 6 | Elo .019 to .287, form −.033 to .069 |

Selection frequently reached a grid boundary. The Elo slope remained positive, while the count and smoothed-form slopes changed sign. Raw form improved average training Brier across folds (.24424 versus .24493 for Elo alone), but its average validation Brier was worse (.24492 versus .24435), as was its pooled forward score. This is consistent with some extra fitting to training variation. The results provide little evidence of stable incremental value from recent form. Strong shrinkage and forecasts near one half could also miss variation. Eleven small validation seasons cannot reliably separate underfitting from changes in league conditions.

All 132 candidate fits and 33 refits ultimately met the documented success and gradient checks. The initial fold-5 raw-form fit at lambda 1 stopped with BFGS precision loss and gradient infinity norm 1.39e−8, above the 1e−8 limit. A curvature setting of 0.4 also failed during diagnosis. The reproducible fallback uses 0.1 after the default 0.9 fails. Both use the same zero initialization, analytical gradient, objective, tolerance and 500-iteration cap. I preserved the initial failure in the candidate ledger. Every accepted fit had status zero. Every logistic probability was finite and in [0,1], and the two fixture perspectives summed to one within 1e−14.

## Reproduction and outputs

Run from the project root with Python 3.11.9 in .venv-verify. NumPy 2.4.6, SciPy 1.17.1 and Matplotlib 3.10.7 were already installed. pip check passed.

~~~powershell
.\.venv-verify\Scripts\python.exe -B scripts/phase_4_2.py
.\.venv-verify\Scripts\python.exe -B -m unittest discover -s tests -v
~~~

- [Fixture predictions](predictions.csv) use the listed home team's perspective for all seven columns. For subsequent prior-fixture exposures, match the prior fixture ID and franchise. Use one minus the stored value if the franchise was away.
- [Candidate fits](candidates.csv) give training and validation scores, iterations, gradient and status. [Selected fits](selected.csv) give fold sizes, selection and refit diagnostics and forward performance. [Coefficients](coefficients.csv) give standardized slopes, intercepts and final scaler parameters.
- [Metrics](metrics.csv) cover each season and subgroup. [Paired differences](paired.csv) give comparison minus reference on common fixtures. [Calibration](calibration.csv) gives fixed width-0.2 bins and counts, including empty bins.
- Figures show [pooled proper scores](scores.pdf), [seasonal Brier differences from legacy Elo](season_differences.pdf) and [ridge forecast reliability](calibration.pdf).

All 34 tests passed. The new tests reran training in a temporary directory, reconstructed evaluation probabilities from the coefficients and historical refit scalers, checked exact ties and evaluation-data isolation, and independently recomputed group counts, metrics, calibration bins and paired differences. SHA-256 verification matched all 131 release files and all 157 pre-run files under data, docs and reports. The sole change to the Phase 4.1 solver utility exposes the BFGS curvature option while preserving its default. No attendance model was fitted or changed.
