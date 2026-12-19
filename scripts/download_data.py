"""Cache public source snapshots and their hashes. Reuse local files on rerun."""
import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path
from urllib.parse import quote
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
OUT = ROOT / "data/processed"
ARCHIVE = "https://cricsheet.org/downloads/bbl_male_json.zip"


def season(y):
    return f"{y}-{(y+1)%100:02}"


def wiki(y):
    return "https://en.wikipedia.org/wiki/" + quote(season(y).replace("-", "–")) + "_Big_Bash_League_season"


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = []
    manifest_path = RAW / "manifest.json"
    previous = {r["file"]:r["sha256"] for r in json.loads(manifest_path.read_text(encoding="utf-8"))} if manifest_path.exists() else {}
    archives = [("bbl_male_json.zip", ARCHIVE), ("wbb_json.zip", "https://cricsheet.org/downloads/wbb_json.zip")]
    pages = [(f"{y}.html", wiki(y)) for y in range(2011, 2026)]
    pages += [(f"women-{y}.html", wiki(y).replace("_Big_Bash", "_Women%27s_Big_Bash")) for y in range(2015,2019)]
    for name, url in archives + pages:
        path = RAW / name
        if not path.exists():
            temp = path.with_suffix(".part")
            subprocess.run([shutil.which("curl.exe") or "curl", "-fLsS", "--retry", "2", "--max-time", "90",
                            "-A", "BBLAttendanceResearch/1.0 (academic season-page collection)", "-o", str(temp), url], check=True)
            temp.replace(path)
            time.sleep(1)
        if name.endswith(".zip"):
            with ZipFile(path) as z:
                assert z.testzip() is None
        else:
            assert "Big Bash League" in path.read_text(encoding="utf-8")
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        if name in previous and digest!=previous[name]:
            raise ValueError(f"Snapshot differs from saved manifest: {name}. Restore the original input or start a separate collection.")
        manifest.append(dict(file=name, url=url, sha256=digest))
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
