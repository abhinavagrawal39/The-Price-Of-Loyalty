"""End-to-end benchmark checks using released fixtures and independent score arithmetic."""
import csv
import math
import sys
import tempfile
import unittest
from pathlib import Path
from statistics import mean
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import phase_3_1 as fixed
from common import read


def load(directory, name):
    with (directory / name).open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


class BenchmarkOutputs(unittest.TestCase):
    def test_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            with patch.object(fixed, "OUTPUT", directory):
                fixed.main()
            forecasts = load(directory, "predictions.csv")
            master = read("bbl_economics_master_v2.csv")
            seasons = sorted({r["season"] for r in master})[4:]
            population = [r for r in master if r["season"] in seasons]
            by_id = {r["match_id"]: r for r in forecasts}
            self.assertEqual(len(by_id),len(forecasts))
            self.assertEqual(set(by_id),{r["match_id"] for r in population})
            groups = {}
            for r in population:
                p = by_id[r["match_id"]]
                self.assertEqual(int(p["fold"]),seasons.index(r["season"])+1)
                for key in ("date","season","home_team","away_team"):
                    self.assertEqual(r[key],p[key])
                if not r["winner"] or r["regulation_tie"]=="1":
                    continue
                early = any(int(r[k+"_team_fixtures_before"])<3 for k in ("home","away"))
                for group in ("pooled",r["season"],"early" if early else "later",
                              "usual" if r["usual_home"]=="1" else "non-usual",
                              "pandemic" if r["pandemic"]=="1" else "non-pandemic"):
                    groups.setdefault(group,[]).append((p,int(r["winner"]==r["home_team"])))
            scores = {}
            for row in load(directory,"metrics.csv"):
                group, model = row["group"],row["model"]
                pairs = groups[group]
                expected = mean((float(p[model])-y)**2 for p,y in pairs)
                self.assertEqual(int(row["n"]),len(pairs))
                self.assertAlmostEqual(float(row["brier"]),expected)
                scores[group,model] = expected
            self.assertEqual(set(scores),{(g,m) for g in groups for m in fixed.MODELS})
            for row in load(directory,"paired.csv"):
                g=row["group"]
                self.assertAlmostEqual(float(row["delta_brier"]),scores[g,row["comparison"]]-scores[g,row["reference"]])
            bins=load(directory,"calibration.csv")
            for model in fixed.MODELS:
                covered=0
                cells=[r for r in bins if r["model"]==model]
                self.assertEqual(len(cells),5)
                for cell in cells:
                    lo,hi=float(cell["lower"]),float(cell["upper"])
                    pairs=[(float(p[model]),y) for p,y in groups["pooled"]
                           if lo<=float(p[model])<hi or float(p[model])==hi==1]
                    self.assertEqual(int(cell["n"]),len(pairs))
                    if pairs:
                        self.assertAlmostEqual(float(cell["home_win_rate"]),mean(y for _,y in pairs))
                    covered+=len(pairs)
                self.assertEqual(covered,len(groups["pooled"]))
            for a,b in (("early","later"),("usual","non-usual"),("pandemic","non-pandemic")):
                self.assertEqual(len(groups[a])+len(groups[b]),len(groups["pooled"]))
            # Default refactor must reproduce every original generated CSV.
            for path in directory.glob("*.csv"):
                self.assertEqual(path.read_bytes(),(fixed.OUTPUT/path.name).read_bytes())
