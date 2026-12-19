py # Release history

**V1** is retained under its original filename and as bbl_economics_dataset_v1_preserved.csv. The original 57-column master, source evidence, original claims and synthetic-free Cricsheet ID field are unchanged. The baseline report and checksum inventory precede the v2 build.

**V2** replays the original ratings, preserves S0, upgrades home designation with explicitly labelled fixture matrices, adds nine reviewed attendance claims and retains rejected counts. The master keeps every fixture. New tables cover team-level histories, within-season and career lags, sporting performance, state-A/state-B expectations, date-specific calendars, shared events, venue coordinates, NOAA station-days, chronological folds and sample definitions. Some historical fixture roles differed from scorecard order. The [row-level audit](data/processed/fixture_matching_audit.csv) identifies those changes. S0's inherited eligibility and reasons describe v1 even where v2 makes a different selection.

The revised primary sample removes the old requirement that the current match produced a decision. It retains a stricter prior-result rule excluding regulation ties. The full v2 coverage and actual sample counts are in reports/feasibility_report.md.

