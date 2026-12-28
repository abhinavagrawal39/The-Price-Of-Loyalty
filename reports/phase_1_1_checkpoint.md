# Verification of the released fixture panel

| Check | Result |
| --- | --- |
| Master | 684 distinct fixtures, 413 columns, 15 seasons, eight franchises |
| Archive coverage | 662 distinct archive IDs, exact set match to men's ZIP JSON members |
| Attendance | 679 accepted, including two closed-event zeros. Five missing |
| S1 | 355 distinct fixtures. Every exported value matches. All master membership flags and reasons match the membership table |
| Forecast matrix | 684 unique fixture rows and 85 columns including identifiers. Every cell matches the corresponding master field |
| Release integrity | All 33 processed CSV SHA-256 values matched. All 11 historical baseline hashes matched using the filenames in the original absolute paths |
| Source integrity | All 98 raw file hashes and sizes matched the source inventory. All 21 original manifest hashes matched. All 69 retrieval log entries matched inventory URLs and timestamps |
| Final integrity | Independent before/after path and SHA-256 comparison of all 131 files under data found zero differences |

Existing tests verified chronological fixture and team histories, both perspectives, season resets, legacy Elo replay, form windows, sample rules, attendance provenance, weather and timing checks, and selected predictor invariance under a changed current result and gate. Inspection of the released forecast columns found identifiers, ratings and pre-fixture histories. The invariance tests perturb selected features and fixtures. They do not certify historical schedule publication times.

Added two tests for exact cross-table agreement, valid fixture dates and season labels, closed-door zeros, probability bounds, and both clubs' immediately previous fixture. The latter independently evaluates prior probabilities, signed and absolute surprise, positive and negative magnitudes, centered probabilities and interactions for both expectation series, including required blanks.
