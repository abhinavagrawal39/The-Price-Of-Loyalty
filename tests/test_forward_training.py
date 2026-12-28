"""Independent export arithmetic and held-out-data checks for chronological ridge fits."""
import csv
import math
import sys
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from common import read
from phase_4_1 import MODELS, PENALTIES, design_matrix, predictors
from phase_4_2 import NAMES, main, select, train_fold
from phase_3_2 import fixed_rows


class ForwardTraining(unittest.TestCase):
    def test_bfgs_retry_preserves_inputs_and_records_failure(self):
        from types import SimpleNamespace
        from unittest.mock import call, patch
        from phase_4_2 import fit_checked
        x=np.array([[-1.],[1.]])
        y=np.array([0.,1.])
        with patch("phase_4_2.fit_ridge",side_effect=[RuntimeError("precision loss"),SimpleNamespace()]) as solver:
            accepted=fit_checked(x,y,.01)
            self.assertEqual(solver.call_args_list,[call(x,y,.01),call(x,y,.01,c2=.1)])
            self.assertEqual(accepted.first_failure,"precision loss")
            self.assertEqual(accepted.line_search_c2,.1)

    def test_tie_and_isolation(self):
        self.assertEqual(select([dict(validation_brier=.24,penalty=p) for p in PENALTIES])["penalty"],1.)
        x=np.arange(20,dtype=float).reshape(-1,1)
        y=np.array([0.,1.]*10)
        parts=dict(train=np.arange(12),validation=np.arange(12,16),evaluation=np.arange(16,20))
        opts,best,s,f,p=train_fold(x,y,parts)
        x2=x.copy()
        x2[16:]*=100
        y[16:]=np.nan
        opts2,best2,s2,f2,_=train_fold(x2,y,parts)
        self.assertEqual(opts,opts2)
        self.assertEqual(best,best2)
        np.testing.assert_equal(s.center,s2.center)
        np.testing.assert_equal(f.x,f2.x)

    def test_exported_folds_and_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)
            main(directory)
            def load(name):
                with (directory/(name+".csv")).open(newline="",encoding="utf8") as f:
                    return list(csv.DictReader(f))
            pred=load("predictions")
            self.assertEqual([r["match_id"] for r in pred],[r["match_id"] for r in fixed_rows("predictions.csv")])
            self.assertEqual(len(set(r["match_id"] for r in pred)),548)
            master={r["match_id"]:r for r in read("bbl_economics_master_v2.csv")}
            rows=read("probability_model_features.csv")
            designs={m:design_matrix([predictors(r) for r in rows],m) for m in MODELS}
            positions={r["match_id"]:i for i,r in enumerate(rows)}
            seasons=sorted({r["season"] for r in rows})
            candidates=load("candidates")
            terms=load("coefficients")
            for sel in load("selected"):
                fold,model=int(sel["fold"]),sel["model"]
                subset=[r for r in candidates if int(r["fold"])==fold and r["model"]==model]
                self.assertCountEqual([float(r["penalty"]) for r in subset],PENALTIES)
                choice=min(subset,key=lambda r:(float(r["validation_brier"]),-float(r["penalty"])))
                self.assertEqual(choice["penalty"],sel["penalty"])
                idx=[i for i,r in enumerate(rows) if seasons[2]<=r["season"]<sel["season"]
                     and master[r["match_id"]]["winner"] and master[r["match_id"]]["regulation_tie"]!="1"]
                x=designs[model]
                self.assertEqual(len(idx),int(sel["n_train"])+int(sel["n_validation"]))
                coef=[r for r in terms if int(r["fold"])==fold and r["model"]==model]
                center=x[idx].mean(axis=0)
                scale=x[idx].std(axis=0)
                np.testing.assert_allclose(center,[float(r["center"]) for r in coef[1:]])
                np.testing.assert_allclose(scale,[float(r["scale"]) for r in coef[1:]])
                beta=np.array([float(r["beta"]) for r in coef])
                for r in pred:
                    if int(r["fold"])==fold:
                        z=(x[positions[r["match_id"]]]-center)/scale
                        self.assertAlmostEqual(float(r[model]),1/(1+math.exp(-beta[0]-z@beta[1:])))
            groups=defaultdict(list)
            for r in pred:
                m=master[r["match_id"]]
                if m["winner"] and m["regulation_tie"]!="1":
                    early=any(int(m[k+"_team_fixtures_before"])<3 for k in ("home","away"))
                    for group in ("pooled",r["season"],"early" if early else "later",
                                  "folds 1-5" if int(r["fold"])<=5 else "folds 6-11",
                                  "usual" if m["usual_home"]=="1" else "non-usual",
                                  "pandemic" if m["pandemic"]=="1" else "non-pandemic"):
                        groups[group].append((r,int(m["winner"]==r["home_team"])))
            self.assertEqual(len(groups["pooled"]),531)
            scores={}
            for r in load("metrics"):
                obs=groups[r["group"]]
                p=np.array([float(v[r["model"]]) for v,_ in obs])
                y=np.array([label for _,label in obs])
                brier=np.mean((p-y)**2)
                scores[r["group"],r["model"]]=brier
                self.assertEqual(len(obs),int(r["n"]))
                for key,value in dict(brier=brier,log_loss=-np.mean(y*np.log(p)+(1-y)*np.log1p(-p)),
                                      accuracy=np.mean((p>=.5)==y),mean_probability=p.mean(),
                                      home_win_rate=y.mean(),calibration_gap=y.mean()-p.mean()).items():
                    self.assertAlmostEqual(value,float(r[key]))
            self.assertEqual(len(scores),len(groups)*len(NAMES))
            for r in load("paired"):
                self.assertAlmostEqual(float(r["delta_brier"]),scores[r["group"],r["comparison"]]-scores[r["group"],r["reference"]])
            for r in load("calibration"):
                lo,hi=float(r["lower"]),float(r["upper"])
                cell=[(float(v[r["model"]]),y) for v,y in groups["pooled"]
                      if lo<=float(v[r["model"]])<hi or float(v[r["model"]])==hi==1.]
                self.assertEqual(len(cell),int(r["n"]))
                if cell:
                    np.testing.assert_allclose(np.mean(cell,axis=0),[float(r["mean_probability"]),float(r["observed"])])
