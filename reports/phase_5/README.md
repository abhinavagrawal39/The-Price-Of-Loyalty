# The Price of Loyalty | Core attendance estimates

On the predetermined 355-fixture S1 sample, I estimate a previous-win × centered legacy probability coefficient of **0.4064** (home-franchise CRV1 SE 0.1723, preliminary 95% interval −0.00094 to 0.81373). A ten-percentage-point increase in prior win probability corresponds to a 0.0406 log-point increase in the fitted win-minus-loss difference at the same controls. The primary interval includes zero. The estimate describes an expectation-dependent association in subsequent attendance. It cannot identify whether spectators updated beliefs about team strength, reacted emotionally to the result, or had already purchased tickets.

## Sample and timing

I preserved every released S1 ID. For each current home club I reconstructed its last recorded fixture in the same season using the full fixture history. I checked the date, opponent sides, official winner, decisive regulation eligibility, previous win probability and released legacy transformations. Of 355 links, 243 followed an away appearance and 112 a home appearance. I joined predictions by that earlier fixture's ID, complemented the earlier home probability for away appearances, and checked forecast season and fold against the chronological manifest. Prior folds' fitting seasons precede the evaluation season. Exposure columns use W, q, q−0.5, W−q and W(q−0.5). Signed surprise is retained for auditing.

The 264 forward matches include 178 previous away appearances and 86 previous home appearances. All 91 other S1 observations precede the first forward evaluation season. There were no ambiguous links or additional losses due to missing controls. The common file has one row per fixture with parallel exposure columns, so every common-sample fit shares identical gates, controls and fixed effects. Legacy and released candidate Elo cover the full history; the controlled seasonal Elo and ridge exports used here start with the 2015–16 evaluation season. I use the 85% retention experiment as the requested seasonal comparison and show the research plan's separately defined candidate Elo alongside it.

## Nested models on full S1

I used natural log attendance, venue, season and visiting-franchise fixed effects, weekend, public holiday, local rivalry, days since the home club's prior fixture and elapsed season days. Alphabetically first levels are the omitted references. I retained the released holiday classification; the previously flagged local-calendar sensitivity remains open.

| Model | N | Rank / residual df | R² / adjusted R² | Residual SD | Previous win | Centered q | W × centered q |
|---|---:|---|---|---:|---:|---:|---:|
| M1 baseline | 355 | 36 / 319 | .8014 / .7796 | .2440 | — | — | — |
| M2 main effects | 355 | 38 / 317 | .8041 / .7812 | .2430 | .0133 | .2890 | — |
| M3 interaction | 355 | 39 / 316 | .8057 / .7823 | .2424 | .0111 | .0890 | .4064 |

In M3 the estimated probability slope after a loss is 0.0890 and after a win is 0.4954. The win coefficient compares the groups at q = 0.50. The three prespecified contrasts below use identical controls. A positive percentage means higher fitted geometric-mean attendance following a win. Intervals are pointwise.

| Prior q | Nearby wins / losses (±0.025) | Win-minus-loss log difference | Fitted geometric-mean difference | Preliminary 95% interval |
|---|---|---:|---:|---|
| .35 | 11 / 8 | −.0499 | −4.87% | −16.04% to +7.79% |
| .50 | 28 / 36 | .0111 | +1.11% | −5.50% to +8.19% |
| .65 | 13 / 10 | .0720 | +7.47% | +4.11% to +10.93% |

The positive pointwise interval at 0.65 answers a different question from the primary interaction test. Its local support is concentrated in particular franchises. I used the conventional home-franchise CRV1 adjustment 8/7 × (N−1)/(N−rank), t with seven degrees of freedom, and transformed the log interval endpoints with 100 × expm1. Eight clusters, cross-club dependence and generated expectations limit this preliminary inference. Bootstrap test inversion and cluster influence remain for Phase 6.

## Expectation sensitivity on identical fixtures

| Prior expectation | Interaction | Preliminary 95% interval | Win-minus-loss fitted geometric-mean difference at .35 / .50 / .65 |
|---|---:|---|---|
| Legacy Elo | .485 | −.042 to 1.011 | −4.11% / +3.12% / +10.89% |
| Controlled 85% retention | .601 | −.159 to 1.361 | −5.82% / +3.06% / +12.79% |
| Released candidate Elo | .456 | −.389 to 1.302 | −3.18% / +3.68% / +11.02% |
| Ridge, Elo only | .381 | −.536 to 1.297 | −2.39% / +3.34% / +9.41% |
| Ridge, raw form | .333 | −.658 to 1.325 | −2.00% / +3.03% / +8.31% |
| Ridge, smoothed form | .246 | −.733 to 1.224 | −0.66% / +3.07% / +6.93% |

All six interactions are positive, but all six intervals include zero. Restricting legacy Elo to the common years itself changes the estimate from .406 to .485. The three ridge designs concentrate more observations near .50. At .65 their local win/loss counts are 3/3, 2/0 and 3/2 respectively. The raw-form estimate there relies on the fitted linear slopes across probabilities and lacks nearby losses. I retain it for transparency.

## Diagnostics and reproducibility

Every model was full rank. Common-sample designs used 34 columns and 230 residual degrees of freedom. For primary M3, the condition number was 576.52 in original units and 6.74 after centering and scaling non-intercept columns. The largest absolute residual was 0.888 log points (fixture 524939 at the Gabba). The largest leverage and Cook's distance belonged to fixture 1152557 at York Park (0.313 and 0.063). I retained these gates. The diagnostics describe individual OLS observations; cluster-level influence requires a separate analysis.

The [primary dataset](primary.csv), [common dataset](common.csv), [fixture audit](fixture_audit.csv) and [stage checks](validation.csv) record construction. The [regression summaries](regressions.csv), [all coefficients](coefficients.csv), [contrasts and local support](contrasts.csv), [expectation comparison](expectation_comparison.csv) and [observation diagnostics](residuals.csv) contain unrounded results. Figures show [primary contrasts](primary_contrasts.pdf) and [interaction sensitivity](interaction_comparison.pdf).

~~~powershell
.\.venv-verify\Scripts\python.exe -B scripts/phase_5.py
.\.venv-verify\Scripts\python.exe -B -m unittest discover -s tests -v
~~~

I recorded the matching results before fitting, then recorded primary model validation before fitting common-sample comparisons. NumPy least squares and a separate pivoted QR solve agreed for every coefficient. Independent tests reconstructed prior identities, the earlier Phase 2.2 matrix, the CRV1 cluster-score covariance and win/loss fitted ratios. All 36 tests passed. SHA-256 checks matched all 131 released data files and all 168 pre-existing files under data, docs and reports. No new dependencies were needed.
