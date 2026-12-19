# Controlled offseason retention

I compared full carry-over with retaining 85% of each club's deviation from the league mean. Both runs use the Phase 3.1 replay, eight initial ratings of 1500, K=20, scale 400, zero home bonus and the same official-result and start-of-day rules. The full-retention forecasts match released legacy Elo on both sides of all 684 fixtures within 1e-12. All legacy evaluation metrics match Phase 3.1 within the same tolerance. I retain legacy Elo as the primary attendance expectation.

| Evaluation fixtures | N | Brier, full | Brier, 85% | Paired difference | Seasons improved / tied / worse |
|---|---:|---:|---:|---:|---:|
| All | 531 | .250142 | .248140 | −.002002 | 8 / 0 / 3 |
| Early | 140 | .250649 | .246077 | −.004572 | 8 / 0 / 3 |
| Later | 391 | .249960 | .248879 | −.001081 | 7 / 0 / 4 |

The difference is 85% minus full carry-over, averaged by fixture. Early means either club had fewer than three recorded fixtures that season before the playing date. The improvement was larger early. The pooled log loss fell from .694467 to .689609, while accuracy at the 0.5 threshold fell from 56.12% to 55.56%. The observed home-win rate was 56.69%. Mean home probabilities were 49.97% and 49.98%, leaving observed-minus-predicted gaps of 6.71 and 6.70 percentage points.

The 85% rule scored worse in 2016–17, 2021–22 and 2025–26. Its paired Brier difference was −.002517 on usual grounds (440 fixtures) and +.000491 elsewhere (91). It was −.002898 outside the pandemic seasons (411) and +.001068 during them (120). Season counts in each stratum use seasons represented there. These are descriptive differences in one league over eleven evaluation seasons. Shared teams, uneven stratum sizes and only two pandemic seasons limit generalization. This comparison alone cannot establish statistical significance or an optimal retention rate.

[Fixture probabilities](predictions.csv) cover all 548 scheduled evaluation fixtures. Read each probability from the named home team's perspective and use its complement for the visitors. Evaluation uses the 531 decisive regulation fixtures. [Metrics](metrics.csv) includes all eleven seasons, group counts, both sets of scores and season-level directions. The [transition table](transitions.csv) gives each franchise's close and opening rating for both runs at all 14 boundaries. The [figure](transitions.pdf) shows the across-club standard deviation at each close and opening. Each boundary was checked for a stable mean, franchise-specific shrinkage and subsequent uninterrupted within-season updates.

## Reproduction and environment

I used the project's .venv-verify interpreter (Python 3.11.9), NumPy 2.4.6, Matplotlib 3.10.7, beautifulsoup4 4.13.5 and tzdata 2026.5. Its installed packages satisfied pip check. Isolated imports resolved inside its own site-packages. The older .venv launcher points to a missing Python installation. No package install or upgrade was needed. The workspace settings select .venv-verify by default and expose scripts to Pylance. If VS Code has a saved interpreter choice, run **Python: Select Interpreter**, choose **Enter interpreter path**, then select **.venv-verify/Scripts/python.exe** in the project root. Runtime and test imports were verified. The live editor's selected interpreter and diagnostics were not observed.

~~~powershell
.\.venv-verify\Scripts\python.exe -I -m pip list --disable-pip-version-check
.\.venv-verify\Scripts\python.exe -I -m pip check
.\.venv-verify\Scripts\python.exe -I -c "import sys,numpy,matplotlib.pyplot,bs4,tzdata;print(sys.executable,sys.version);print(numpy.__file__,matplotlib.pyplot.__file__);print(sys.path)"
Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue
.\.venv-verify\Scripts\python.exe -B scripts/phase_3_2.py
.\.venv-verify\Scripts\python.exe -B -m unittest discover -s tests -v
~~~

All 25 tests passed, including a temporary-directory Phase 3.1 integration run, an unequal-rating unresolved tie and the controlled retention tests. I compared SHA-256 hashes with Get-FileHash: all 131 original data paths and hashes matched the release inventories, all six Phase 3.1 files matched the pre-run snapshot, and repeating Phase 3.2 produced byte-identical CSVs and PDF.
