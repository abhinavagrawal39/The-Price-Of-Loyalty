# Economic robustness of the attendance interaction

On the same 355 S1 fixtures, my estimate changes from **0.4064** in the primary model to **−0.0404** when I jointly omit rivalry, fixture spacing and season progression. The sign therefore depends on the controls. Adding the two pre-result team ratings gives **0.2798**. I retain legacy Elo and the original M3 specification. The sole primary test remains the restricted home-franchise bootstrap, with **20/256 = 0.078125** at zero and a detected 95% confidence set of **[−0.07275, 0.83485]**. [Phase 6.1 inference](../phase_6_1/README.md)

The interaction measures how the fitted win-minus-loss difference in log attendance changes with the focal club's prior win probability. In primary M3, a 0.10 increase in that probability corresponds to a 0.0406 log-point increase in the difference. The table and figure give descriptive home-franchise CRV1 intervals for the sensitivities. All 28 reported designs have full numerical rank and eight franchises. I used the covariance multiplier G/(G−1) × (N−1)/(N−rank) and seven reference degrees of freedom. Each table row gives its fixture-ID fingerprint, seasons, prior wins and losses, support, rank, SE, interval and comparison estimate. Signed, absolute and percentage changes use the named reference. [Specification table](specifications.csv) · [Coefficient figure](comparison.pdf)

## Fixture definitions and influence

I rebuilt S0 through S11 on the released master and checked every pairwise intersection by ID. S2 reproduces S1. S4 reproduces S3 because its near-capacity exclusion removes no additional eligible gate. S0 has 343 fixtures, including 340 in S1. I keep the preserved v1 export and its historical reproduction checks as the S0 reference. [Membership and overlap](membership.csv) · [Historical replication record](../baseline_audit.md)

| Population change from S1 | N | Prior wins / losses | Interaction | CRV1 SE |
|---|---:|---:|---:|---:|
| Primary S1 | 355 | 172 / 183 | .4064 | .1723 |
| S7, prior probability from .35 through .65 | 290 | 136 / 154 | .4510 | .3714 |
| S8, preceding appearance away | 243 | 110 / 133 | .2782 | .3023 |
| S9, preceding completed fixture | 363 | 176 / 187 | .3893 | .1608 |
| S5, allow archive gaps | 370 | 180 / 190 | .4115 | .1958 |
| S6, allow verified non-usual home grounds | 369 | 181 / 188 | .3926 | .1868 |
| Exclude York Park and Kardinia Park together | 345 | 168 / 177 | .3191 | .1292 |

After prior wins, S1 probabilities have median .528 and interquartile range .456–.604. After losses the median is .481 and the interquartile range is .416–.547. Restricting to S7 removes 36 wins and 29 losses. The estimate rises .0446, but its SE more than doubles and the descriptive interval widens to [−.4272, 1.3291]. Within .025 of .35, .50 and .65, S7 has 7/6, 28/36 and 8/5 wins/losses, respectively. Support at the edges is thin even inside the central range.

For S9 I used the focal club's last completed fixture in the same season and counted days from that fixture. On every common S1 ID the preceding fixture, outcome, oriented probability, centered probability, interaction and spacing agree. The S9 change comes entirely from eight additional gates. S5 and S6 add different observations under separate eligibility rules.

York Park has four S1 gates, including the three highest leverages (.313, .307 and .301). The six Kardinia Park leverages range from .214 to .234. York Park fixture 1152557 has the largest Cook's distance (.0625). Gabba fixture 524939 has the largest absolute studentized residual (−3.87) and second-largest Cook's distance (.0463). The joint venue exclusion lowers the estimate by .0873, or 21.5%. I kept the individual gates in S1. Across the eight previously verified club deletions, the interaction ranges from .2023 when Melbourne Renegades are omitted to .4809 when Sydney Thunder are omitted. [Fixture influence](../phase_5/residuals.csv) · [All eight club deletions](../phase_6_1/franchises.csv)

## Comparisons on identical gates

| Change | N | Matched M3 | Alternative | Alternative SE |
|---|---:|---:|---:|---:|
| Omit rivalry, spacing and season progression | 355 | .4064 | −.0404 | .2928 |
| Replace venue effects with home-franchise effects | 355 | .4064 | .3286 | .1555 |
| Add State A home and upcoming-opponent Elo ratings | 355 | .4064 | .2798 | .1646 |
| Use log nominal occupancy as the outcome (S3) | 228 | .6020 | .5406 | .1700 |
| Add prior run-rate differential (S10) | 344 | .5362 | .5397 | .1321 |
| Add observed minimum and maximum temperature and rainfall (S11) | 324 | .4463 | .4270 | .1625 |
| Add school-holiday indicator | 268 | .4915 | .3655 | .1786 |
| Add scheduled local hour group | 111 | .2521 | .2141 | .3360 |
| Use full-day government holiday dates | 289 | .4223 | .4148 | .2595 |

Each usual S1 ground maps to one home franchise. Replacing venue effects reduces rank from 39 to 35. The reduced-control model has rank 36. Its joint omission does not isolate the contribution of any single control. Adding State A strength raises rank from 39 to 41 and the condition number of the standardized design from 6.74 to 7.71. The 31% attenuation is consistent with persistent strength accounting for part of the association. I verified both club identities and ratings at the start of the preceding fixture date. Only 22 of 355 upcoming pairings have a dated schedule published before that cutoff. The remaining 333 use the eventual opponent.

The capacity sample covers seven seasons. Gates and nominal capacities are positive, and log occupancy equals log attendance minus log capacity on each fixture. Capacity availability and exclusion of gates above nominal capacity can select the sample. Event-specific sellable capacity is unknown. On S10 I oriented the preceding batting-minus-opposition run rate to the current home club. Conditioning on realized performance changes the meaning of the result comparison because targets, innings length and other match circumstances affect run rates. On S11 the three measurements describe the station day retrospectively. Spectators' forecasts at purchase time are unavailable. The school control uses supported capital-city calendars. Scheduled hours cover only four seasons. I used the reported observations for each pair without imputation.

On the 264 matched forward fixtures, the Phase 5 interactions are .4845 for legacy Elo, .6013 for controlled 85% retention, .4564 for released candidate Elo, .3805 for ridge Elo, .3334 for ridge with raw form and .2455 for ridge with smoothed form. Moving from full S1 to matched legacy Elo accounts for +.0781 before changing the expectation measure. I checked all six preceding-fixture joins and orientations, including 178 prior away appearances, and reused the estimates. All six descriptive intervals include zero. The raw-form model has no nearby prior losses at .65. [Phase 5 common-sample comparisons](../phase_5/expectation_comparison.csv)

## Supplementary derby diagnostics

I investigated the control sensitivity after completing the 28 specifications above.

I reconstructed the planned M0 baseline with an intercept, venue and season fixed effects on the same 355 fixture IDs as M1–M3. I used natural log attendance and explicit reference-category indicators. M1 adds visiting-franchise effects and the five scheduling controls. M2 adds previous win and centered prior probability. M3 adds their interaction.

| Model | N | Rank | R² |
|---|---:|---:|---:|
| M0 | 355 | 24 | .653141 |
| M1 | 355 | 36 | .801359 |
| M2 | 355 | 38 | .804107 |
| M3 | 355 | 39 | .805676 |

| Diagnostic | N | Rank | Interaction | Home-franchise CRV1 SE |
|---|---:|---:|---:|---:|
| Primary M3 | 355 | 39 | .40639 | .17226 |
| Omit rivalry | 355 | 38 | .00524 | .29120 |
| Omit fixture spacing | 355 | 38 | .36366 | .16691 |
| Omit season progression | 355 | 38 | .40609 | .17704 |
| Omit all three | 355 | 36 | −.04039 | .29284 |
| Non-derby fixtures only | 325 | 38 | .46456 | .27113 |

I removed the all-zero rivalry column on the non-derby subset. Both the project covariance utility and a separate sandwich calculation using the eight franchise score vectors gave .27113, with correction (8/7) × (324/287). A separate review obtained the same coefficient and reported an SE of .1659, which I could not reproduce under that convention. The available evidence does not establish the source of the discrepancy.

The 30 derbies averaged 34,450 spectators and the remaining 325 games averaged 20,781. Removing the rivalry control changes the fitted relationship substantially even with identical gates. Deleting each derby in turn left a difference of .3512–.4455 between estimates with and without rivalry. The non-derby subset gives additional descriptive evidence of a positive association, with substantial uncertainty. These comparisons cannot identify a causal effect or isolate spectator beliefs from ticket timing and persistent team appeal.

## Calendar evidence

I defined the alternative as a named full-day public holiday in the government calendar for the fixture's local date and jurisdiction. I compared the cached national and state entries with the Nager.Date records. The government files cover 289 S1 fixtures in 2014–2025. Restricting to those dates moves the original estimate from .4064 to .4223. Changing the coding on those same IDs then moves it by −.0074. The other 66 have no comparable cached government year and are individually marked outside the panel. [Fixture-level source audit](calendar_audit.csv) · [Release source attribution](../../DATA_SOURCES.md)

Six Adelaide fixtures change from 1 to 0 under the full-day rule. They are **756757, 1195589, 1324646, 1386113, 1443073 and 1493254**. Each fell on 31 December, when the listed SA holiday covered 7 p.m. to midnight. The first three have no supported scheduled local start. The last three list 18:45. These records establish the holiday window and do not establish actual time spent at the ground. [SafeWork SA historical calendar](https://www.safework.sa.gov.au/__data/assets/pdf_file/0007/235474/Public-Holidays-since-2007.pdf)

On Sunday 26 January 2020 the jurisdiction records support 0 for NSW fixture 1195626 and 1 for SA fixture 1195627. Both jurisdictions list Monday 27 January. SafeWork SA's historical rule also recognizes the Sunday in SA. I retained the government entries for WA fixture 1023605 and VIC/QLD fixtures 1324647 and 1324648 on 1 January despite the fallback provider's omissions. Hobart fixture 524927 fell on Sunday 1 January 2012. Tasmania's statutory substitution places that holiday on Monday 2 January, supporting the released 0. I retained the common government-calendar coverage rule for estimation. [SafeWork SA date rules](https://www.safework.sa.gov.au/__data/assets/pdf_file/0007/235474/Public-Holidays-since-2007.pdf) · [Tasmanian Statutory Holidays Act, section 4(a)](https://www.legislation.tas.gov.au/view/whole/html/inforce/current/act-2000-096)

## Verification

I reproduced the Phase 6.1 tables in a temporary directory and checked deletion-based CV3, season CRV1, leverage, partial leverage and both confidence-set boundaries. The reported effective cluster count of 7.125 is G*(0) under the zero-ICC partial-leverage convention. The inversion tolerance bounds the numerical bracket around each detected boundary. Separate statistic tolerances handle numerical ties. Shared preceding fixtures and opponents can link the eight home clusters. Aggregate gates and the timing of ticket purchases limit a causal or individual-loyalty interpretation.

I independently rebuilt all 28 interaction estimates and clustered SEs by partial regression, including the six carried forward from Phase 5. The complete suite passed 46 tests. SHA-256 comparisons matched all 131 released data files and all 42 pre-existing report tables and figures in the pre-run inventory. I used the project's Python 3.11.9 environment.

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
.\.venv-verify\Scripts\python.exe -B scripts/phase_6_2.py
.\.venv-verify\Scripts\python.exe -B -m unittest discover -s tests -v
~~~
