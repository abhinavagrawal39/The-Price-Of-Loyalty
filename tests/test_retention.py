"""Checks specific to the controlled, predeclared retention experiment."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from common import TEAMS, read
from phase_3_1 import replay
from phase_3_2 import SETTINGS, check_transitions, fixed_rows


class RetentionExperiment(unittest.TestCase):
    def test_boundary_then_date_batched_updates(self):
        def row(i, day, season, winner):
            return dict(match_id=str(i), date=day, season=season, usual_home="1",
                        home_team=TEAMS[0], away_team=TEAMS[1], winner=winner,
                        regulation_tie="0", result_status="decided")
        a=row(1,"01","s1",TEAMS[0])
        b=row(2,"02","s2",TEAMS[0])
        c=row(3,"02","s2",TEAMS[1])
        d=row(4,"03","s2",TEAMS[0])
        forecasts=replay([d,c,b,a], SETTINGS)
        self.assertEqual(forecasts["2"],forecasts["3"])
        self.assertEqual(replay([a,b],SETTINGS)["2"],forecasts["2"])
        changed=replay([a,dict(b,winner=TEAMS[1]),c,d],SETTINGS)
        self.assertEqual(changed["3"],forecasts["3"])
        for model,retention in (("full",1.),("partial",.85)):
            gap=20*retention
            p=1/(1+10**(-gap/400))
            self.assertAlmostEqual(forecasts["2"][model],p)
            self.assertAlmostEqual(forecasts["2"]["away_rating_"+model],1500-gap/2)
            # Two opposing outcomes at the same frozen probability.
            after=1500+gap/2+20*(1-2*p)
            self.assertAlmostEqual(forecasts["4"]["home_rating_"+model],after)
            self.assertNotEqual(changed["4"][model],forecasts["4"][model])

    def test_all_transitions_and_control_predictions(self):
        fixtures=read("bbl_economics_master_v2.csv")
        forecasts=replay(fixtures,SETTINGS)
        transitions=check_transitions(fixtures,forecasts)
        seasons=sorted({r["season"] for r in fixtures})
        self.assertEqual({(r["season"],r["franchise"]) for r in transitions},
                         {(s,t) for s in seasons[1:] for t in TEAMS})
        for r in fixtures:
            self.assertAlmostEqual(forecasts[r["match_id"]]["full"],float(r["home_win_probability_legacy"]),places=12)
        exported=fixed_rows("predictions.csv")
        self.assertEqual({r["match_id"] for r in exported},
                         {r["match_id"] for r in fixtures if r["season"] in seasons[4:]})
        for r in exported:
            self.assertAlmostEqual(forecasts[r["match_id"]]["full"],float(r["legacy"]),places=12)

    def test_retention_exports(self):
        import csv
        import math
        import tempfile
        from collections import defaultdict
        from statistics import mean
        from unittest.mock import patch
        import phase_3_2 as experiment

        master={r["match_id"]:r for r in read("bbl_economics_master_v2.csv")}
        reference=fixed_rows("predictions.csv")
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)
            with patch.object(experiment,"OUTPUT",directory):
                experiment.main()
            def exported(name):
                with (directory/name).open(newline="",encoding="utf8") as f:
                    return list(csv.DictReader(f))
            predictions=exported("predictions.csv")
            self.assertEqual(len(predictions),len(reference))
            groups=defaultdict(list)
            for row,ref in zip(predictions,reference):
                for key in ("match_id","date","season","fold","home_team","away_team"):
                    self.assertEqual(row[key],ref[key])
                self.assertAlmostEqual(float(row["full"]),float(ref["legacy"]))
                r=master[row["match_id"]]
                if not r["winner"] or r["regulation_tie"]=="1":
                    continue
                early=any(int(r[s+"_team_fixtures_before"])<3 for s in ("home","away"))
                for group in ("pooled",r["season"],"early" if early else "later",
                              "usual" if r["usual_home"]=="1" else "non-usual",
                              "pandemic" if r["pandemic"]=="1" else "non-pandemic"):
                    groups[group].append((row,int(r["winner"]==r["home_team"])))
            metrics=exported("metrics.csv")
            self.assertCountEqual([r["group"] for r in metrics],list(groups))
            for record in metrics:
                obs=groups[record["group"]]
                self.assertEqual(int(record["n"]),len(obs))
                season_errors=defaultdict(list)
                for row,y in obs:
                    season_errors[row["season"]].append((float(row["partial"])-y)**2-(float(row["full"])-y)**2)
                deltas=[mean(v) for v in season_errors.values()]
                for field,count in (("improved",sum(d<0 for d in deltas)),("tied",deltas.count(0)),("worse",sum(d>0 for d in deltas))):
                    self.assertEqual(int(record[field]),count)
                self.assertAlmostEqual(float(record["delta_brier"]),mean(d for v in season_errors.values() for d in v))
                for model in ("full","partial"):
                    pairs=[(float(row[model]),y) for row,y in obs]
                    rate=mean(y for p,y in pairs)
                    avg=mean(p for p,y in pairs)
                    expected=dict(brier=mean((p-y)**2 for p,y in pairs),
                                  log_loss=mean(-math.log(p if y else 1-p) for p,y in pairs),
                                  accuracy=mean((p>=.5)==y for p,y in pairs),mean_probability=avg,
                                  home_win_rate=rate,calibration_gap=rate-avg)
                    for key,value in expected.items():
                        self.assertAlmostEqual(float(record[model+"_"+key]),value)
            for path in directory.iterdir():
                self.assertEqual(path.read_bytes(),(experiment.OUTPUT/path.name).read_bytes())
