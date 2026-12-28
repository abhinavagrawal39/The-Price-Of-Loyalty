"""Run both releases offline, test them, and optionally verify a second complete build."""
import argparse,hashlib,io,unittest
from common import OUT,ROOT
import run_pipeline
from v2_build import build
from v2_audit import main as audit


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def generate():
    for module in (run_pipeline.download_data,run_pipeline.extract_attendance,run_pipeline.clean_data,run_pipeline.merge_data,
                   run_pipeline.feature_engineering,run_pipeline.validate_data):module.main()
    if digest(OUT/"bbl_economics_dataset.csv")!=digest(OUT/"bbl_economics_dataset_v1_preserved.csv"):
        raise ValueError("Baseline reproduction differs from the preserved release")
    build()
    audit()
    return {p.name:digest(p) for p in sorted(OUT.glob("*.csv"))}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--verify-repeat",action="store_true")
    repeat=parser.parse_args().verify_repeat
    hashes=generate()
    if repeat:
        again=generate()
        if hashes!=again:raise ValueError(f"Nondeterministic outputs: {[k for k in hashes if hashes[k]!=again.get(k)]}")
    pins=ROOT/"reports/release_checksums.csv"
    if pins.exists():
        import csv
        with pins.open() as f:expected={r["file"]:r["sha256"] for r in csv.DictReader(f)}
        if hashes!=expected:raise ValueError("Processed files differ from the pinned release. Compare the SHA-256 inventory.")
    else:
        pins.write_text("file,sha256\n"+"".join(f"{k},{v}\n" for k,v in hashes.items()),encoding="utf8")
    # A dataset rebuild precedes the downstream forecast and attendance exports.
    tests=unittest.TestSuite(
        unittest.defaultTestLoader.discover(str(ROOT/"tests"),pattern=module)
        for module in ("test_pipeline.py","test_v2.py","test_release_tables.py")
    )
    buf=io.StringIO()
    result=unittest.TextTestRunner(stream=buf,verbosity=2).run(tests)
    msg=buf.getvalue()
    nfail=len(result.failures)+len(result.errors)
    report=f"# Validation test report\n\n{result.testsRun-nfail} passed, {nfail} failed. Verified {len(hashes)} processed CSV fingerprints. "
    report+=("Two consecutive complete builds produced identical CSV bytes." if repeat else "Build checked against the release fingerprint inventory.")
    report+="\n\nWarnings retained in the data include unmatched source claims, unreported washout gates, nominal capacity overruns and unavailable historical clock times. See the quality audit.\n\n"+chr(96)*3+"\n"+msg+chr(96)*3+"\n"
    (ROOT/"reports/validation_test_report.md").write_text(report,encoding="utf8")
    print(msg)
    if not result.wasSuccessful():raise SystemExit(1)


if __name__=="__main__":main()

