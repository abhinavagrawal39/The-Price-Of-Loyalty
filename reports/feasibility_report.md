# Dataset feasibility report

The released fixture inventory has 684 rows and 413 columns. Of 662 Cricsheet matches, 662 have accepted gates. All-source coverage is 679/684. Prior coverage was 654 archive matches and 671 overall. Eight previously disputed fixtures received documented selections. Competing published numbers remain in the ledger.

Sample | Fixtures | Clubs | Seasons | Prior wins | Prior losses | Median gate | Median prior p
--- | --- | --- | --- | --- | --- | --- | ---
master | 684 | 8 | 15 | 311 | 299 | 17106.0 | 0.501
S0 | 343 | 8 | 13 | 167 | 176 | 20368.0 | 0.501
S1 | 355 | 8 | 13 | 172 | 183 | 20457.0 | 0.501
S2 | 355 | 8 | 13 | 172 | 183 | 20457.0 | 0.501
S3 | 228 | 8 | 7 | 105 | 123 | 21368.0 | 0.502
S4 | 228 | 8 | 7 | 105 | 123 | 21368.0 | 0.502
S5 | 370 | 8 | 13 | 180 | 190 | 20384.0 | 0.5
S6 | 369 | 8 | 13 | 181 | 188 | 20152.0 | 0.5
S7 | 290 | 8 | 13 | 136 | 154 | 20083.0 | 0.5
S8 | 243 | 8 | 13 | 110 | 133 | 20642.0 | 0.5
S9 | 363 | 8 | 13 | 176 | 187 | 20444.0 | 0.501
S10 | 344 | 8 | 13 | 167 | 177 | 20605.0 | 0.5
S11 | 324 | 8 | 13 | 153 | 171 | 20422.0 | 0.501

S1 admits 7 attended current no-results/abandonments. The strict binary exposure excludes previous regulation ties, including super-over decisions. The legacy S0 flag retains its original treatment. S1 includes 15 fixtures outside S0 and excludes 3 original members. The gate-attribution alternative has 356 observations. Missing event capacity does not affect S1 eligibility.

## Research designs supported by the observations

The primary sample supports a parsimonious pooled attendance analysis with team and season effects. Eight franchises provide few independent team clusters. Separate venue and club effects can be difficult to identify at conventional home grounds. Prior win/loss and its interaction with a pre-match probability can be studied within the common-support region. Extreme probability intervals have sparse opposing outcomes. Inspect [support counts](../data/processed/probability_support.csv) before specifying ranges. 2 S1 intervals have fewer than five examples of at least one outcome.

Asymmetric forecast errors have both signs in S1. Signed surprise equals win minus probability and equals positive magnitude minus negative magnitude. Conditional on a win its magnitude is 1−p, conditional on a loss it is p. The interaction with centered probability is Yp−0.5Y. Avoid fitting exact linear combinations together. Current uncertainty equals 4p−4p². Entropy is another symmetric function of p. Descriptive [candidate correlations](../data/processed/candidate_correlations.csv) use pairwise complete S1 observations; sample sizes are reported.

Fixture spacing is observable in local calendar days, including the distinction between time since a played decision and time since an abandoned fixture. Sporting-quality analysis has 344 S10 fixtures with a prior innings rate differential. Chasing, shortened games, powerplays and D/L rules affect comparisons. The state-A scenario holds the future opponent identity fixed retrospectively. State-B strength incorporates the previous result and can mediate an association.

Only 163 fixtures have a scheduled timestamp with a supported UTC conversion. Actual start and ticket-purchase timestamps are unavailable. Station-day weather is realized and may include hours after the match. Nominal capacity, limited variation in predicted probabilities and endogenous demand at popular venues constrain interpretation. Individual loyalty, causal response and statistical power cannot be established from row counts.

See [group distributions](../data/processed/sample_group_coverage.csv), [missingness](../data/processed/sample_missingness.csv), [sample overlap](../data/processed/sample_overlap.csv), [exclusion counts](../data/processed/sample_exclusions.csv) and [data limitations](../DATA_LIMITATIONS.md).
