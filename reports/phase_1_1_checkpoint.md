# The Price of Loyalty | Phase 1.1 checkpoint

**18 December 2026. Ready for Phase 2.** All requested counts matched. The primary export equals the S1-filtered master by fixture ID and all 413 columns. The final suite passed all 17 tests.

## Starting condition and decisions

The extracted workspace contained the v1 and v2 data, source snapshots, processing and reproduction scripts, documentation, release audits, two unittest modules and a copied virtual environment. Git reported no repository at this path or its parents. The copied environment recorded Python 3.11.0 and pointed to an absent base interpreter. Neither python nor the py launcher was on PATH.

Provisioned Python 3.11.9 from the Python NuGet distribution under .python311 and created .venv-verify. Reused the supplied pure-Python packages for offline verification. The environment contains beautifulsoup4 4.13.5, tzdata 2026.5, soupsieve 2.10 and typing_extensions 4.16.0, plus pip and setuptools. pip check found no broken requirements. The release plotting dependency was unnecessary. An initial dependency-copy attempt produced an import error for bs4. Recreating the verification environment and copying packages with explicit destination names resolved it.

## Direct verification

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

## Findings and disposition

- **Critical.** The unusable copied environment blocked test execution. The separate verification environment resolves this. No data correction was indicated.
- **Important before modelling.** Use the probability matrix and the chosen chronological fold. Keep identifiers separate from inputs, respect the State A versus State B cutoff, and avoid algebraically redundant surprise or uncertainty terms. These design choices apply when specifying the model.
- **Known research limitations from the release.** Most gates use secondary evidence, some fixtures share admission, nominal capacity can differ from usable seats, and a full schedule revision history is unavailable. Prior probabilities are constructed expectations. Realized weather and updated ratings have different information cutoffs. The attendance panel has previously been inspected.
- **Optional.** The historical release report records byte-identical repeat builds. This checkpoint verified the shipped bytes and did not repeat those builds.

## Execution record

Selected commands executed from the project root in PowerShell:

~~~powershell
git status --short --branch
.\.venv\Scripts\python.exe -V
curl.exe -fLsS https://api.nuget.org/v3-flatcontainer/python/3.11.9/python.3.11.9.nupkg -o "$env:TEMP\loyalty-python3119.zip"
Expand-Archive "$env:TEMP\loyalty-python3119.zip" .python311
.\.python311\tools\python.exe -m venv --clear .venv-verify
.\.venv-verify\Scripts\python.exe -V
.\.venv-verify\Scripts\python.exe -m pip check
.\.venv-verify\Scripts\python.exe -m pip list --disable-pip-version-check
.\.venv-verify\Scripts\python.exe -B -m unittest discover -s tests -p test_release_tables.py -v
.\.venv-verify\Scripts\python.exe -B -m unittest discover -s tests -v
Get-ChildItem data -File -Recurse | Get-FileHash | Export-Csv "$env:TEMP\loyalty-checkpoint-before.csv" -NoTypeInformation
$after=Get-ChildItem data -Recurse -File | Get-FileHash
Compare-Object (Import-Csv "$env:TEMP\loyalty-checkpoint-before.csv") $after -Property Path,Hash
~~~

The snapshot was taken before validation. Manifest comparisons used Import-Csv and the stored hashes. A read-only Python check compared archive IDs, forecast matrix cells and retrieval metadata. Focused run 2/2. Final discovery 17/17 in 2.431 seconds, including all 15 original tests.

## Workspace changes

Created .gitignore, tests/test_release_tables.py and this record. Local runtime directories .python311/ and .venv-verify/ are ignored. Temporary files include the runtime download and the pre-verification hash inventory. Processing scripts, requirements, original tests, source records, released outputs and sample definitions were preserved. No Git history was initialized or pushed. Phase 1.1 ends here.
