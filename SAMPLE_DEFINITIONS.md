# Sample construction

I record sample membership and exclusion reasons in [sample_membership.csv](data/processed/sample_membership.csv). To reproduce a sample, select rows in the master with its S flag equal to 1. The samples overlap, so I do not add their sizes as if they were separate sets of matches. The [coverage summary](data/processed/sample_coverage_summary.csv) gives counts and distributions, the [intersection table](data/processed/sample_overlap.csv) gives pairwise overlap and the [exclusion table](data/processed/sample_exclusions.csv) counts overlapping reasons.

![Prior wins and losses across expected-probability intervals in the primary sample](reports/primary_probability_support.png)

| Sample | Operational rule |
| --- | --- |
| S0 | The original analysis_eligible flag, including the original gate and designation decisions, current-result restriction and treatment of super-over wins. The original-sample export uses the original 57 columns and values. |
| S1 | Archive ID, positive accepted gate, conventional home ground, regular season, outside the two pandemic seasons and no men's/WBBL shared venue-day. Requires a same-season immediately preceding binary result and its legacy probability. Current result is unrestricted. |
| S2 | S1 with explicit fixture (H) or labelled home/visitor matrix. An equal count to S1 means all its designations could be verified in these sources. They are largely secondary evidence. |
| S3 | S1 with usable nominal occupancy, including its source, ranging from zero to one. |
| S4 | S3 with occupancy below 0.95. This prespecified sensitivity uses nominal capacity. Unknown denominators cannot qualify. Equal S3 and S4 counts mean the cutoff removes no additional rows. It does not measure sellouts. |
| S5 | S1 with the archive-ID restriction lifted. Supplementary fixture results and attendance must satisfy the other criteria. Those fixtures lack current ball-by-ball metrics. |
| S6 | S1 with the usual-ground restriction relaxed only for explicitly designated regional or documented relocated fixtures. The other pandemic and shared-day restrictions remain. |
| S7 | S1 with prior legacy p in [0.35, 0.65], prespecified, descriptive. See both win and loss counts by interval in probability_support.csv. |
| S8 | S1 where the home club's immediately previous fixture was away. |
| S9 | S1 evaluated with the preceding completed fixture's probability and binary outcome. Use home_completed_* exposure fields and home_days_since_previous_completed_fixture. An official decision via a regulation tie remains ineligible as a binary exposure. |
| S10 | S1 with both prior innings observed sufficiently to calculate the previous match's run-rate difference. |
| S11 | S1 with quality-accepted TMIN, TMAX and PRCP from the chosen station on the match date. These are retrospective controls. |

S1_attributable_overlap optionally admits a shared venue-day if the association separately reported its men's gate. All other primary conditions still apply. Potential overlap alone does not establish that one ticket covered both events.

The v2 home assignment audit uses the checked match number, unordered participants and explicit matrix orientation. I use S0 to replicate the first release. Reapplying its description to the corrected v2 fields can change membership. The sample-specific prior-result summaries use the immediately preceding fixture except for S9. At master level some prior fixtures have probabilities but no binary result.

