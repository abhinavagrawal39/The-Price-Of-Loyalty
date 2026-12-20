# Data dictionary

## V2 field families

I keep the original 57-column dictionary below for replication. The v2 master retains the historical identifiers and adds the following field families; the [variable-level availability manifest](data/processed/feature_availability_manifest.csv) enumerates the full schema.

| Family | Meaning and unit |
| --- | --- |
| home_assignment_basis, home_assignment_confidence | Revised evidence and explicit/inferred confidence. Original home_basis and analysis_eligible refer to v1. |
| venue_id, city, state, latitude, longitude, iana_timezone, regional | Stable physical-ground identifier, locality and state, decimal degrees, IANA zone and a non-capital-metro flag. |
| scheduled_*, actual_start_timestamp, local_start_time | Original clock text, supported ISO local/UTC scheduled times and local HH:MM. Actual starts remain blank. |
| club_remaining_regular_fixtures_as_published, club_days_to_next_as_published | Remaining fixtures after the current one and days to next on the identified club's dated preseason schedule. |
| event_group_id, potential_shared_admission, confirmed_shared_admission, separate_count_documented | Venue-day group, overlap warning, documented shared event and evidence of separate attendance counts. Unknown confirmation is blank. |
| capacity_value, capacity_type, capacity_reference_date, event_capacity_known | Nominal people and evidence type, exact reference date when known, and event-denominator verification. Flags retain above-one or near-capacity gates. |
| home_previous_*, away_previous_* | Exact prior within-season fixture's IDs, side, expected probability and ratings, score/result flags, lagged innings measures, surprise magnitudes, centered probability and interaction. |
| home_completed_*, away_completed_* | Corresponding fields for the most recent scored fixture. Use the separately exported elapsed days when an intervening fixture was undecided. |
| state_a_*, state_b_*, *_elo_change_a_to_b | Before the past result and before the current fixture. Elo quantities are points. Probability, surprise and form are unitless. |
| *_legacy, *_candidate | Identifies the rating specification. Original unsuffixed probability and rating fields retain the v1 legacy meanings. |
| formN_scores, formN_n, formN_mean, *_n, *_win_rate, ew_form, ew_n | Last N completed scores, contributing count, mean score; analogous group counts/win rates and exponentially weighted score. Side prefixes identify the club. |
| previous performance measures | Team-perspective regulation runs, wickets, legal balls, extras, boundaries, dots, target, margins in their native units and runs per over. Blank if inapplicable or unavailable. Current values live in the separate match-performance table. |
| tmax_c, tmin_c, rainfall_mm, precipitation_indicator, wind_mean_ms | Realized station-day Celsius, millimetres, positive measured rain and m/s. Station ID, distance in km, URL and weather_observation_date accompany them. |
| S0 through S11, *_reasons | Membership and overlapping reasons. S1_attributable_overlap is an alternative gate-attribution sensitivity flag. |

Detailed formulas, chronology and missingness conventions are in [feature engineering](FEATURE_ENGINEERING.md), [sample definitions](SAMPLE_DEFINITIONS.md) and [limitations](DATA_LIMITATIONS.md).

The unit is one men's BBL fixture. UTF-8 CSV, header row, comma delimiter, ISO dates. An empty cell denotes unknown, disputed or inapplicable, as described below. Binary flags use 1 for yes and 0 for no. Attendance and capacity are people. Rates and probabilities are fractions.

## Identity, schedule and location

| Field | Definition |
| --- | --- |
| match_id | Unique text key. Cricsheet's numeric filename stem when available. A wiki-prefixed fixture key identifies a match absent from the archive. Read as a string. |
| cricsheet_id | Cricsheet filename stem only. Blank for supplementary fixtures. |
| season | Two-year Australian summer, e.g. 2011-12. |
| date | Australian match date from the season fixture. Exact dates must agree for a Cricsheet link. |
| team1, team2 | Canonical opponents in the Wikipedia scorebox's presentation order. This can reflect innings order. Use only as identifiers and join by the unordered pair. |
| home_team, away_team | Designated or inferred fixture sides. A nominal home side can play at a neutral ground. |
| home_basis | Explicit (H) in scorebox, otherwise first-listed side in the linked scorecard's match slug. A conventional-ground fallback is available in code. Scorecard order is weaker evidence than an explicit home marker. |
| venue | Canonical ground, matched across sponsorship names. The mapping CSV retains the original source labels. |
| usual_home | Home club matches the conservative club-to-ground list in clean_data.py. Includes established second grounds such as York Park for Hobart and Kardinia Park for the Renegades. Regional venues without a rule receive zero. |
| venue_disagreement | Cricsheet and the fixture identify different canonical grounds. For supplementary rows only one source is available. |
| fixture_source_url | Permanent Wikipedia revision and scorebox fragment. Cricsheet URL and file hashes are in the raw manifest. |
| weekend | Saturday or Sunday on the local match date. |
| rivalry | Sydney Sixers–Thunder or Melbourne Stars–Renegades derby. |
| playoff | A knockout-stage fixture, including qualifiers, challengers and finals as well as semifinals. |
| pandemic | Season indicator for 2020-21 or 2021-22. It does not measure the restrictions applicable at an individual ground. |
| same_ground_mens_doubleheader | Two men's fixtures on the same local date at this ground. |
| wbbl_same_ground | At least one WBBL fixture on that local date and ground. Source coverage combines Cricsheet with all four overlapping 2015-16 through 2018-19 women's season pages. A shared date is a proxy for possible shared admission. |

## Attendance, results and audit fields

| Field | Definition |
| --- | --- |
| attendance | Accepted published spectator count. A closed-to-spectators event is a structural zero. Unreported washouts and unresolved disagreements are blank. |
| attendance_source_url | Selected claim's URL. Additional claims and citations are in attendance_ledger.csv. |
| attendance_status | accepted, missing (no numeric claim), or conflict (unresolved differences in value or venue). |
| conflicting_counts | More than one distinct numeric value among venue-compatible claims, including subsequently adjudicated cases. |
| closed_event | Accepted zero public attendance. Both observed zeros in this release come from explicit closure evidence. |
| evidence_count | Number of ledger claims linked by the date and unordered pair. Multiple presentations can come from the same publisher. |
| stadium_capacity | Nominal stadium capacity published on the corresponding season page. Requires a single consistent figure for that season and ground. No carry-forward or reverse calculation from a rounded percentage. |
| capacity_source_url | Wikipedia revision supplying that season's denominator. |
| occupancy_rate | Attendance / stadium_capacity, rounded to six decimals. Blank if either input is missing. Values above 1 remain visible for review. |
| winner | Canonical winning side. Includes a super-over or other archive tiebreak winner. Blank if undecided. |
| match_result | Source fixture's result text, sometimes including wiki markup for a rain rule or tiebreak. |
| result_status | decided, tie, no result, abandoned or cancelled. For unresolved outcomes the wording follows the available record. |
| no_play | The fixture text explicitly records no play, abandonment without a ball, or cancellation. An attended abandonment can still have a gate. |
| analysis_eligible | Baseline sample membership. Requires a matched archive record, accepted attendance, within-season previous home surprise, usual home ground, a decided regular-season fixture, and no pandemic or shared venue-day flag. |
| exclusion_reasons | Pipe-separated reasons why the baseline omits a row. Blank for eligible rows. |

## Pre-match variables

The `home_` and `away_` prefixes below identify the current fixture side. Team history follows the club through home, away, neutral and playoff fixtures, including supplementary matches outside the men's archive. The pipeline emits every feature for one calendar day before applying results for that day. It fails on two fixtures for the same club on one date because start-time ordering would need verification.

| Field or suffix | Definition |
| --- | --- |
| elo | Rating immediately before play. All eight clubs begin at 1500 before the first season. Ratings carry across seasons. |
| win_probability | For team A, p = 1 / (1 + 10^((Elo_B − Elo_A)/400)). No fitted home advantage, probability calibration or full-sample parameter tuning. |
| competitive_uncertainty | 4p(1−p), symmetric in the two clubs and maximal at 1 for a 50–50 contest. |
| previous_match_id | ID of the side's immediately preceding recorded fixture this season, including an attended or unattended abandonment. Blank at season entry. |
| previous_result | That side's win, loss, tie or recorded nondecision on the previous fixture. |
| days_since_previous | Calendar days since the preceding recorded fixture within season. Measures fixture spacing and can include a washout. |
| previous_surprise | Previous fixture score less that team's own pre-match probability. Win = 1, loss = 0, unresolved tie = 0.5. Blank if that fixture had no scorable result or if it was the season opener for the club. |
| positive_surprise | max(previous_surprise, 0). |
| negative_surprise | max(−previous_surprise, 0). This is a **nonnegative magnitude**. Both components are blank when the surprise is unknown. |
| recent_form | Average score over the last up to five scored fixtures within season, omitting no-results. Blank before the first scorable result. |
| winning_streak, losing_streak | Consecutive immediately preceding wins or losses this season. A tie, nondecision or season boundary ends the streak. |

After a scored fixture, Elo changes by 20 × (score − pre-match probability). Nondecisions leave ratings unchanged. All lagged variables except Elo reset at season boundaries. The fixed rating specification represents an explicit research assumption.

## Timing for econometric use

Attendance is the dependent variable. Same-match winner, match result, no-play status, occupancy, scorebox order, audit flags and sample membership must stay out of the pre-match predictor set. In particular, occupancy contains attendance itself. The reference time for a pre-match feature is immediately before the fixture. Earlier ticket-sale decisions require a different cutoff and transaction timestamps. The historical capacity reports serve as descriptive denominators. Their original publication times relative to kickoff have not been established.

