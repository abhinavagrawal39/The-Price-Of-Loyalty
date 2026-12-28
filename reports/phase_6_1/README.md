# Inference for the previous-result interaction

I retain all 355 S1 fixtures, the released legacy Elo expectation and the Phase 5 M3 controls and fixed effects. The design has rank 39 and 316 residual degrees of freedom. The interaction estimate is **0.40639**. A 0.10 increase in the prior win probability corresponds to a 0.04064 log-point increase in the fitted win-minus-loss difference in subsequent home attendance. My prespecified two-sided restricted bootstrap test gives **20/256 = 0.078125** at zero. I do not reject a zero interaction at 5%.

| Method | SE used for t | t at zero | Two-sided p | 95% interval or detected set |
|---|---:|---:|---:|---|
| Home-franchise CRV1, t(7) | .17226 | 2.35915 | .05040 | [−.00094, .81373] |
| Home-franchise WCR11, enumerated | .17226 | 2.35915 | .078125 | [−.07275, .83485], numerical inversion |
| Home-franchise CV3, t(7) | .22129 | 1.83650 | .10890 | [−.11687, .92965] |
| Season CRV1, t(12), descriptive | .27471 | 1.47933 | .16482 | [−.19216, 1.00494] |

I use the cluster-score sandwich with multiplier G/(G−1) × 354/316. There are eight home franchises and thirteen seasons. All coefficient estimates and CRV1 standard errors agree with Phase 5; a second cluster-score calculation checks the full covariance. For CV3 I rebuild the fixed effects after each deletion and calculate variance as (7/8) times the sum of squared departures of deletion estimates from the **full-sample** estimate. All eight reduced designs identify the interaction, with ranks 37 or 38. I follow the small-cluster inference and leverage guidance of [MacKinnon, Nielsen and Webb (2023), Journal of Econometrics 232, 272–299](https://doi.org/10.1016/j.jeconom.2022.04.001).

## Test inversion

For each null I impose the interaction coefficient and estimate the remaining coefficients by pivoted QR. The direct reference adds the restricted residuals, signed once per home franchise, to the restricted fitted log attendance. Each of the 256 responses gets an unrestricted refit and its own CRV1 studentizer. I count absolute statistics at least as extreme as the observed statistic, including numerical ties (relative tolerance 1e−10, absolute 1e−12). The inversion tolerance bounds the numerical bracket around a detected boundary. The statistic-comparison tolerances handle ties separately. All-positive weights reproduce the observed t; all-negative weights reverse its sign. This yields paired tail counts and coarse attainable p-values. Exact enumeration eliminates simulation error, while the bootstrap inference still relies on the cluster model.

For repeated nulls I cache projections of the restricted residual, which varies linearly with the null. Both the numerator and each cluster score vary linearly; the studentizer is recalculated from the latter at every null. I compared every sign pattern with direct refits at zero, at the estimate, and around both detected boundaries. The largest absolute t difference was below 2e−13. All tested variances were positive and finite.

I retained nulls with p strictly above .05. I searched 8,193 locations over [−2.349800, 3.162583], spaced .00067290 apart, and refined each change in acceptance to a bracket narrower than 1e−9. One connected component was detected, from −.072747195 to .834853246. The included boundary approximations had 14/256; points 1e−7 outside had 12/256. Zero is inside, consistent with the test. Additional probes at ±32, ±128 and ±1,024 observed SEs from the estimate each gave 2/256. This finite search does not certify the unsearched tails or rule out components narrower than a grid step. [Sampled p-values](p_curve.csv) · [Confidence-set calculation](confidence_set.csv) · [Inversion plot](inversion.pdf) · [Direct checks](verification.csv)

## Influence and dependence

Omitting Melbourne Renegades gave the largest change, from .4064 to .2023 (−.2041). Omitting Sydney Thunder gave the highest estimate, .4809. These deletion estimates describe sensitivity. None changes the primary population. Perth had the largest interaction partial leverage (.2120), yet its deletion shifted the coefficient by only −.0022. Its local win/loss probability ranges overlap from .500 to .762. The Renegades had partial leverage .1800 and the largest overall cluster leverage (5.925).

I measure overall cluster leverage as the sum of the hat diagonals for that club (total 39). Interaction partial leverage is the club's share of the squared interaction after residualizing against all nuisance regressors (total one). The inverse sum of squared shares gives **7.125 effective clusters**, G*(0) under the zero-ICC partial-leverage convention, as a concentration diagnostic. I retain seven reference degrees of freedom for home clustering. The [franchise table](franchises.csv) gives counts, within-club common probability ranges, rank, leverage and influence for each club. [Deletion estimates](deletions.pdf)

York Park accounted for the three largest observation leverages (.313, .307 and .301) and only four S1 games. Fixture 1152557 there had the largest Cook's distance (.0625). Brisbane fixture 524939 at the Gabba had the largest absolute internally studentized residual (−3.87) and the second-largest Cook's distance (.0463). I retain both. Sixty prior fixture IDs occur twice as exposures, linking different clubs to opposite outcomes from the same match. Shared opponents and season-wide shocks can also link home clusters. Season clustering captures within-season dependence but leaves possible persistent cross-season club effects unresolved.

## Economic interpretation and verification

At prior probabilities .35, .50 and .65, the Phase 5 fitted geometric-mean attendance differences after a win versus a loss were −4.87%, +1.11% and +7.47%. The corresponding **pointwise conventional CRV1** intervals were [−16.04%, +7.79%], [−5.50%, +8.19%] and [+4.11%, +10.93%]. The last comparison tests the win-minus-loss difference at .65; it does not establish that this difference varies with probability. Only 13 prior wins and 10 losses were within .025 of .65. Aggregate gates and constructed expectations cannot identify individual loyalty or causal responses.

~~~powershell
.\.venv-verify\Scripts\python.exe -B scripts/phase_6_1.py
.\.venv-verify\Scripts\python.exe -B -m unittest discover -s tests -p test_cluster_inference.py -v
.\.venv-verify\Scripts\python.exe -B -m unittest discover -s tests -v
~~~

The Phase 5 temporary-directory test independently rebuilds the matched designs, expected probability orientation, coefficients, comparison estimates, residuals, leverage, standardized residuals and Cook's distances. Synthetic tests cover nonzero restrictions, all signs, sandwich arithmetic, ties, disconnected and empty inversions, singular designs and zero residual variance. An initially failing duplicate-column test exposed an insufficient default QR rank threshold. I set the relative threshold to matrix dimension times machine epsilon and reran the analysis and suite. All 40 tests passed. Get-FileHash comparisons verified all 131 original data files against the release manifests and all 48 pre-existing report files against the pre-run inventory. The existing suite reruns earlier pipelines in temporary directories. Phase 6.1 itself reads the accepted forecasts and uses only the existing numerical environment. [Inference estimates](inference.csv)
