# Baseline release audit

Before v2 construction, the master was copied byte for byte to data/processed/bbl_economics_dataset_v1_preserved.csv. SHA-256 of both files was a61a4e9389c024fe94e848a6c7c06261aa9f76b9acd1b056d129139050b1e2ad. The original six-stage pipeline ran against its pinned raw inputs and regenerated every original processed CSV with the same SHA-256 as the pre-run inventory in baseline_checksums.csv. All seven original tests passed.

The reproduced audit counts 684 unique fixtures and IDs, 662 archive IDs, 671 accepted gates, 654 accepted archive matches, eight unresolved conflicting gates and five missing gates. The ledger contains 883 claims, the mapping contains 99 labels, and the master has 57 fields. The original conservative selection has 343 fixtures. See data_quality_report.md for the original per-season distributions, source disagreements, duplicate claims, capacity and coverage audit. The v2 team-history validation replays ratings independently and compares every previous-fixture join against the preserved release.

The original match result is a post-match field, and scorebox side order can reflect batting order. Distinct grounds with different names in Perth and Sydney remain separate. Original carry-over Elo and season-reset form run over all fixtures. Calendar-date batching prevents cross-match information passing between simultaneous or unordered same-day fixtures. Actual ticket purchase timing is unavailable.

