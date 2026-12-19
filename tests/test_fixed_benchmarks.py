import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from common import TEAMS, read
from phase_3_1 import bin_index, metrics, replay, split_manifest, target


class FixedBenchmarks(unittest.TestCase):
    def fixture(self, mid, day, winner, season="s1", tie="0", usual="1"):
        return dict(match_id=mid, date=day, home_team=TEAMS[0], away_team=TEAMS[1],
                    season=season, winner=winner, usual_home=usual, regulation_tie=tie,
                    result_status="decided" if winner else "no result")

    def test_date_batch_and_information_cutoff(self):
        a = self.fixture("a", "01", TEAMS[0])
        b = self.fixture("b", "01", TEAMS[1])
        c = self.fixture("c", "02", TEAMS[0])
        d = self.fixture("d", "03", TEAMS[0])
        original = replay([a,b,c,d])
        self.assertEqual(original["a"],original["b"])
        self.assertEqual(replay([d,b,a,c]),original)
        changed = replay([dict(a,winner=TEAMS[1],attendance="9999"),b,c,d])
        for mid in ("a","b"):
            self.assertEqual(changed[mid],original[mid])
        self.assertNotEqual(changed["c"]["legacy"],original["c"]["legacy"])
        self.assertAlmostEqual(changed["c"]["frequency"],1/4)
        for mid in ("a","b","c"):
            self.assertEqual(original[mid],replay([a,b,c])[mid])
            self.assertEqual(original[mid],replay([a,b,dict(c,winner=TEAMS[1]),d])[mid])

    def test_update_rules_and_offseason(self):
        a = self.fixture("a","01",TEAMS[0],tie="1")
        b = self.fixture("b","02","",usual="0")
        c = self.fixture("c","03",TEAMS[1],season="s2",usual="0")
        d = self.fixture("d","04","",season="s2")
        r = replay([a,b,c,d])
        opening = 1/(1+10**(-35/400))
        self.assertIsNone(target(a))
        self.assertIsNone(target(b))
        self.assertAlmostEqual(r["a"]["candidate"],opening)
        self.assertEqual(r["c"]["frequency"],.5)
        self.assertEqual(r["d"]["frequency"],1/3)
        self.assertEqual(r["b"]["home_rating_legacy"],1510)
        self.assertEqual(r["c"]["home_rating_legacy"],1510)
        gap = 48*(1-opening)
        self.assertAlmostEqual(r["b"]["candidate"],1/(1+10**(-gap/400)))
        self.assertAlmostEqual(r["c"]["candidate"],1/(1+10**(-.85*gap/400)))

    def test_split_and_scored_inventory(self):
        master = read("bbl_economics_master_v2.csv")
        seasons = sorted({r["season"] for r in master})
        manifest = split_manifest(seasons)
        self.assertEqual([dict(r,fold=str(r["fold"]-5)) for r in manifest if r["fold"]>5],
                         read("chronological_splits.csv"))
        evaluated = set()
        for fold in range(1,12):
            roles = {r["season"]:r["role"] for r in manifest if r["fold"]==fold}
            j=fold+3
            expected = ["warmup"]*2+["train"]*(j-3)+["validation","evaluation"]+["unused future"]*(len(seasons)-j-1)
            self.assertEqual([roles[s] for s in seasons],expected)
            evaluated.add(seasons[j])
        p = replay(master)
        for pred in p.values():
            for model in ("equal","frequency","legacy","candidate"):
                self.assertTrue(0 <= pred[model] <= 1)
        self.assertEqual(sum(target(r) is not None for r in master if r["season"] in evaluated),531)

    def test_calibration_and_metric_arithmetic(self):
        for p, bin_id in ((0,0),(.199999,0),(.2,1),(.4,2),(.6,3),(.8,4),(1,4)):
            self.assertEqual(bin_index(p),bin_id)
        for p in (-.001,1.001,float("nan")):
            with self.assertRaises(ValueError):
                bin_index(p)
        m = metrics([(.5,1),(.25,0)])
        self.assertEqual(m["accuracy"],1)
        self.assertEqual(m["calibration_gap"],.125)
        self.assertEqual(m["brier"],(.25+.0625)/2)
        self.assertAlmostEqual(m["log_loss"],-math.log(.5*.75)/2)

    def test_unresolved_tie_with_unequal_ratings(self):
        a = self.fixture("a","01",TEAMS[0])
        b = dict(self.fixture("b","02","",tie="1"),result_status="tie")
        c = dict(self.fixture("c","03",""),home_team=TEAMS[1],away_team=TEAMS[0])
        replayed = replay([a,b,c])
        self.assertIsNone(target(b))
        self.assertEqual(replayed["b"]["frequency"],replayed["c"]["frequency"])
        for model,k,bonus in (("legacy",20,0),("candidate",24,35)):
            p = replayed["b"][model]
            self.assertGreater(p,.5)
            new_home = replayed["b"]["home_rating_"+model]+k*(.5-p)
            new_away = replayed["b"]["away_rating_"+model]+k*(.5-(1-p))
            self.assertAlmostEqual(replayed["c"]["away_rating_"+model],new_home)
            self.assertAlmostEqual(replayed["c"]["home_rating_"+model],new_away)
            self.assertAlmostEqual(1-replayed["c"][model],1/(1+10**((new_away+bonus-new_home)/400)))
