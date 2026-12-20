# Feature construction

## Chronology and expectations

I start every club at 1500 in the legacy Elo replay, with K=20, scale 400 and full carry-over between seasons. For rating difference d, p=1/(1+10^(−d/400)). The update is K(y−p). Super-over winners receive 1 and losers 0 in the legacy model. Undecided fixtures have no update. An unresolved tie would score 0.5. Binary surprise samples exclude previous regulation ties even if a super over produced an official winner. I include all fixtures in the chronological history, including the 22 outside Cricsheet, and compare Elo team by team against v1 after any home-assignment correction.

I also retain a separate candidate with K=24, a home advantage of 35 rating points at conventional home grounds and season-start retention of 0.85 around the league mean. I specify these settings in advance. Run v2_build.py with --help for alternative K, home bonus, retention, neutral treatment and near-capacity threshold. Run modified settings in a separate checkout to preserve the released fingerprints. Fields with _legacy or _candidate identify the expectation used. Unsuffixed v1 spelling refers to the original legacy series. I do not select rating parameters from attendance.

## Histories and lag semantics

Team IDs are the eight stable canonical franchise names. For each fixture the history has two perspectives with opponent, result, probability, Elo update and four within-season lag pointers. The career pointer also crosses the season boundary. Completed means scorable official outcome. The previous fixture can be unplayed or indecisive; completed and immediate lags remain separate. Scheduled timestamps have a supported timezone, while the actual first-delivery clock is unknown. Same-day snapshots precede any update that day. No club appears twice on the same local day in this release.

For both sides, previous_ and completed_ fields name the precise lagged fixture. Probability and pre/post Elo belong to the current club as it appeared in that earlier fixture. If y is binary and the prior regulation result was decisive, signed surprise is y−p, positive and negative magnitudes are max(y−p,0) and max(p−y,0), absolute surprise is |y−p|, centered probability is p−0.5 and the interaction is y(p−0.5). Empty exposure follows an undecided previous fixture. A previous probability can still be known for an abandoned fixture.

I construct form windows from up to 3, 5 and 10 prior completed fixtures in the same season and retain counts, means and scores in oldest-first order. EW form starts at the first completed score and uses weight 0.35 on each new score. The recent opponent rating averages the last five completed opponents' **pre-match** Elo. Career, location, head-to-head and venue rates include preceding completed fixtures across seasons. Counts accompany every aggregate. Congestion and spacing use recorded fixtures, include washouts, and reset at season boundaries. The preceding seven days exclude the current date and include day −7. Streaks terminate at nondecisions.

## Information states and uncertainty

I use State A for the start-of-day rating vector before the immediately previous fixture. I take the upcoming opponent's rating from that same vector, even if it played between the two fixtures. Its upcoming matchup probability is a reconstructed scenario with retrospectively identified opponents. State B uses updated current-fixture ratings and form. Changes are B minus A. Updated controls can condition on consequences of the previous outcome.

Uncertainty U=4p(1−p) already ranges from zero to one. Entropy uses natural logs with 0 log 0 defined as zero. The master also provides (p−0.5) in absolute value, p² and the absolute Elo gap. Signed surprise, the two magnitudes, raw outcomes and probabilities, and the quadratic uncertainty terms contain exact algebraic relationships.

## Sporting performance and calendar

I aggregate regulation innings only. A delivery is legal unless it is a wide or no-ball. Score is runs.total plus innings-level pre/post penalties. Extras include those penalties. Wickets count dismissals except retired hurt, including run-outs. Wickets taken means opposition wickets lost, distinct from bowler-credited wickets. Four and six counts use batter runs and exclude non-boundaries. Dot balls require a legal delivery with zero total runs. Run rate is runs × balls_per_over / legal balls. An innings that never began has missing measures. Super overs, powerplay counts, supersubs and recorded miscounted overs are flagged. Chase target overs convert the over part and ball part separately. Balls remaining is reported only for a successful wicket-margin chase with a known ball target. D/L targets and shortened matches remain identifiable. Victory margins use the original run or wicket units.

Year, month, weekday, elapsed season days and signed distances to Christmas/New Year use the ground's local calendar. The season start is the first recorded playing date, available from that day on. Published times with explicit offsets/abbreviations, and the explicitly AEDT 2024–25/2025–26 pages, convert to UTC and the venue IANA timezone. Unzoned earlier listings remain verbatim; the associated clock-derived variables are blank. I define evening as a local start at 17:00 or later. I keep nominal capacities tied to their source season.

I select the closest weather station within 50 km with TMIN/TMAX/PRCP inventory coverage that year, using the inventory metadata retrospectively. Failures of a daily QC flag and −9999 are missing. Temperature is Celsius, rainfall mm and wind m/s, from source tenths. I do not interpolate missing observations, switch stations in response to the gate or treat station observations as fan forecasts.

