# Reproducing the research

A fresh checkout needs the separately supplied verified BBL v2 archive. Extract it at the project root, preserving the original `data/raw/` and `data/processed/` trees and attribution notices. The [source inventory](data/processed/data_source_manifest.csv) and [processed checksums](reports/release_checksums.csv) identify the 98 raw files and 33 processed tables. See the [source notes](DATA_SOURCES.md) for access and reuse conditions.

I used 64-bit Python 3.11.9 on Windows. Activate a Python 3.11 environment and run these commands in PowerShell from the project root. I use one OpenBLAS thread for numerical reproducibility.

~~~powershell
python -m pip install -r requirements.txt
$env:OPENBLAS_NUM_THREADS = '1'
python -m pip check
python -B scripts/phase_2_2.py
python -B scripts/phase_3_1.py
python -B scripts/phase_3_2.py
python -B scripts/phase_4_1.py
python -B scripts/phase_4_2.py
python -B scripts/phase_5.py
python -B scripts/phase_6_1.py
python -B scripts/phase_6_2.py
python -B -m unittest discover -s tests -v
~~~

The scripts regenerate the fixture-level predictions, attendance samples, matching audit, residuals and calendar audit. Run them in order before the full test suite, which reads those exports. Links to these files and the archived data in the supporting reports resolve locally after these steps.

## Optional data rebuild

With the complete archive and curl available, run `python -B scripts/run_release.py --verify-repeat` before the analysis sequence. This offline rebuild checks the preserved v1 master, builds the processed tables twice, compares their fingerprints and runs the dataset tests. Omit `--verify-repeat` for one build.

For historical replication, `python scripts/run_pipeline.py` rebuilds v1. Its `analysis_eligible` flag defines the original sample. The revised analysis uses [S1](SAMPLE_DEFINITIONS.md).
