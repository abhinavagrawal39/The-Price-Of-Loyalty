# Validation test report

15 passed, 0 failed. Verified 33 processed CSV fingerprints. Two consecutive complete builds produced identical CSV bytes.

Warnings retained in the data include unmatched source claims, unreported washout gates, nominal capacity overruns and unavailable historical clock times. See the quality audit.

```
test_aliases_dates_and_team_order (test_pipeline.ResearchChecks.test_aliases_dates_and_team_order) ... ok
test_complete_fixture_inventory (test_pipeline.ResearchChecks.test_complete_fixture_inventory) ... ok
test_conflicts (test_pipeline.ResearchChecks.test_conflicts) ... ok
test_identifiable_gates (test_pipeline.ResearchChecks.test_identifiable_gates) ... ok
test_prefix_and_current_outcome_invariance (test_pipeline.ResearchChecks.test_prefix_and_current_outcome_invariance) ... ok
test_prior_identity_sign_and_reset (test_pipeline.ResearchChecks.test_prior_identity_sign_and_reset) ... ok
test_shared_gates_zero_and_no_play (test_pipeline.ResearchChecks.test_shared_gates_zero_and_no_play) ... ok
test_all_legacy_form_and_calendar_features (test_v2.V2.test_all_legacy_form_and_calendar_features) ... ok
test_attendance_and_historical_cases (test_v2.V2.test_attendance_and_historical_cases) ... ok
test_information_cutoffs_and_future_invariance (test_v2.V2.test_information_cutoffs_and_future_invariance) ... ok
test_ratings_history_lags_and_signs (test_v2.V2.test_ratings_history_lags_and_signs) ... ok
test_regulation_innings_and_balls (test_v2.V2.test_regulation_innings_and_balls) ... ok
test_sample_rules (test_v2.V2.test_sample_rules) ... ok
test_time_capacity_and_weather (test_v2.V2.test_time_capacity_and_weather) ... ok
test_universe_and_duplicates (test_v2.V2.test_universe_and_duplicates) ... ok

----------------------------------------------------------------------
Ran 15 tests in 2.621s

OK
```
