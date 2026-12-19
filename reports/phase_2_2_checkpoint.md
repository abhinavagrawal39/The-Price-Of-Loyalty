# The Price of Loyalty | Phase 2.2 checkpoint

**Ready for Phase 3 review.** All 355 S1 fixtures support the expanded primary design. The full forward forecast design can supply lagged logistic probabilities for 264 of them. These are eligibility counts before estimation. The analysis used fixture identities, covariate values and descriptive attendance summaries. No forecast training, regression fitting or significance testing took place.

The [descriptive tables](phase_2_2_tables.md) give season, club, venue, support and fold counts. The figures show [gate and log-gate distributions](attendance_distributions.pdf), [seasonal coverage](attendance_coverage.pdf) and [prior probability support](primary_probability_support.png). The third is the original release figure. Its bin counts were independently reproduced.

## Attendance, selection and support

The S1 gate averaged 21,936 spectators, compared with a median of 20,457. The middle half ranged from 13,500 to 28,609 and the 5th to 95th percentile from 8,020 to 41,891. The longer upper tail compresses on the natural-log scale (mean 9.871, median 9.926, SD 0.520). Percentiles use linear interpolation. The minimum of 4,101 at Sydney Thunder versus Adelaide in 2012 is supported by accepted season scorebox claim C0042. The maximum of 68,124 at the 2026 Melbourne derby has both an organiser report and a season table entry. Both remain in S1. These sources establish the recorded gate without resolving individual ticket purchases.

The two excluded pandemic seasons have 61 accepted gates each and zero S1 fixtures. Forecasting still uses their sporting history. Elsewhere S1 contributes 16–46 gates per season, 39–50 per home franchise and 4–47 per venue. Three master gates are missing in 2023–24 and two in 2024–25. S1's selection rule and gate availability are distinct sources of coverage differences.

Previous wins (172) have mean prior p of 0.525 and losses (183) mean 0.481. There are 347 distinct probabilities. The two groups' observed ranges intersect from 0.219 to 0.762. Range overlap alone can hide empty neighborhoods. In the inclusive central band [0.35, 0.65], 136 previous wins and 154 losses reproduce S7. Only eight rows lie below 0.25 and five at or above 0.75. Within ±0.025 of 0.35, 0.50 and 0.65 respectively there are 11/8, 28/36 and 13/10 wins/losses. Both outcomes occur near 0.50 for every franchise. At 0.65 Perth supplies six of the ten nearby losses, and neither outcome occurs nearby for Sydney Thunder. At 0.35 neither occurs nearby for Perth or Melbourne Stars. The pooled interaction has variation in both groups. The outer contrasts rely more heavily on linearity and particular franchises. Retain full S1, the central-region sensitivity and the leave-one-franchise-out diagnostic.

## Design and timing

M3 adds derby status (30 fixtures), days since the host's preceding fixture (median 4, range 2–11) and linear season progression (median day 22, range 2–53) to the earlier controls, exposure and interaction. Weekend (111) and public holiday (43) vary. All eight visitors are represented. I checked derby identities, weekend dates, spacing and elapsed days against fixture dates, and holiday alignment against the current fixture's calendar record and holiday name. A part-day holiday flag can cover hours outside play. Match spacing counts washouts and the season clock starts with the first recorded fixture.

With an intercept and first alphabetical reference levels, the 355 × 39 primary design has rank 39. The ratio of largest to smallest singular value is 576.52 in original units and 6.74 after centering and scaling every non-intercept column to unit population SD. The latter supports a numerical explanation for much of the raw ratio. The reduced specification has rank 36. Venue indicators span home-franchise effects in S1. Full indicator sets with an intercept, or signed surprise added alongside prior probability and outcome, create exact dependencies. Rare venue levels and limited local overlap still matter even at full rank.

Controls refer to the realized current pairing, venue and date. Rescheduling could follow earlier results or external shocks. Historical publication times are incomplete. State A freezes ratings before the prior result, whereas State B ratings and form incorporate it. Realized weather is a retrospective gate control. Of 355 S1 gates, 229 have nominal capacity and occupancy, but only 228 meet S3/S4's valid occupancy rule. School-holiday and scheduled-hour analyses have 268 and 111 matched rows. All three weather controls are jointly usable for 324 S11 rows. Compare the base and augmented models on each identical subset.

## Forecast design and offseason strength

All planned logistic inputs match the released forecast matrix and its date-batched availability flags. Legacy home rating gap ranges from −229.84 to 255.53. Away gap reverses its sign, and legacy home probability is a deterministic transformation of the gap. Use one gap and an intercept in the nested Elo-only logistic comparison. Add home-minus-away form and window-count differences in the expanded model. No current results or attendance enter either design. Counts can coincide and saturate. In 347 decisive fixtures both windows are full, so their count difference is zero there. All eleven training matrices nevertheless have four independent columns including the intercept.

Of 663 decisive regulation fixtures, 190 qualify as early because at least one club has fewer than three previously recorded fixtures. In 71 at least one club is on its first recorded fixture, while 76 lack historical mean form for at least one side. A prior nondecision can leave form empty even after the opener. Assign 0.5 only at count zero and preserve both counts in the source features. The difference-based specification cannot distinguish two empty windows from two equal full windows solely by the count difference. Report the early diagnostic separately.

Five added folds evaluate 2015–16 through 2019–20 and the six released folds continue through 2025–26. There are 531 distinct evaluation fixtures across these seasons. The first fold trains on 33 decisive games (16 home wins, 17 losses), validates on 33 and evaluates on 35. Its expanded design is identifiable and ridge fitting is feasible, but one small season gives noisy penalty selection and calibration. Report fold-specific counts and scores before pooling. The five added folds yield 127 linked S1 observations and the six released folds yield 137. Each link uses the prior fixture ID, verifies team side, date, season and prior probability. Forecast comparisons retain those common rows. Full-S1 legacy Elo remains the primary exposure.

Legacy and candidate home probabilities average 0.501 and 0.543. Their rating distributions and the observed 112 franchise transitions are in the tables. Legacy carries the previous season-end rating forward exactly. Candidate offseason shrinkage moves a rating 6.24 points on average in absolute value (maximum 22.01). I checked each next-season entry against its prior season-end value, reconstructing only the last update using the released result rule. The candidate also changes K and home advantage, so its descriptive differences cannot isolate retention. For Phase 3, compare retention 0.85 versus 1.00 about the league mean with initial 1500, scale 400, K=20, zero home bonus, the identical fixture history, official super-over updates and date batching. Compare the same decisive fixtures using paired Brier differences overall and in the fixed early/later groups. No alternative retention replay has been run.

## External odds

The provider describes a workbook starting in 2011–12, with home/away odds averaged across bookmakers and additional opening, minimum, maximum and closing fields from its season labelled 2013. Its terms limit the data to personal use and prohibit reposting. They do not establish permission for the intended research publication or sharing. The provider describes closing odds generally as final pre-event quotes, which may incorporate match-day news. The BBL listing gives neither per-quote timestamps nor a precise opening snapshot, panel weighting or tie/super-over settlement definition. Fixture inventory claims do not establish nonmissing paired odds. I did not download the workbook. Research permission, actual row coverage, market compatibility and cutoff remain open. A consistently timed panel average is eligible for consideration only after its construction is documented. [BBL data description and terms](https://www.aussportsbetting.com/data/historical-twenty20-big-bash-results-and-odds-data/) · [Provider explanation of closing odds](https://www.aussportsbetting.com/guide/other-topics/beating-the-closing-odds-line-spread/)

## Reproduction and verification

From the project root I used the working Python 3.11.9 interpreter with the supplied environment's NumPy and Matplotlib packages. No installation was needed.

~~~powershell
$env:PYTHONPATH=(Resolve-Path .venv/Lib/site-packages).Path
.\.venv-verify\Scripts\python.exe -B scripts/phase_2_2.py
.\.venv-verify\Scripts\python.exe -B -m unittest discover -s tests -v
$expected=Import-Csv "$env:TEMP\loyalty-checkpoint-before.csv"
$actual=Get-ChildItem data -Recurse -File | Get-FileHash
Compare-Object $expected $actual -Property Path,Hash
~~~

The script's focused assertions passed, the existing suite passed 17/17 and the path/hash comparison against the Phase 1.1 snapshot returned zero differences across 131 raw and processed files. The temporary inventory is specific to this workspace. The shipped manifests remain the portable release references. The analysis script writes only the tables and two new figures. The other changes are the research plan and this checkpoint report. No release file or historical report was rewritten.
