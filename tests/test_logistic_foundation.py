import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from common import read
from phase_3_1 import target
from phase_3_2 import fixed_rows
from phase_4_1 import (GAP, fit_ridge, history_inputs, objective, partitions, predictors,
                       probabilities, standardized_split)
from v2_history import history


class LogisticFoundation(unittest.TestCase):
    def test_feature_orientation_and_missingness(self):
        row={GAP:"40"}
        for side,scores in (("home",[1,0,.5,1,1]),("away",[0,.5])):
            row[side+"_form5_scores"]="|".join(map(str,scores))
            row[side+"_form5_n"]=len(scores)
            row[side+"_form5_mean"]=np.mean(scores)
        x=predictors(row)
        self.assertEqual(x[GAP],40)
        self.assertAlmostEqual(x["form_mean_difference"],.7-.25)
        self.assertEqual(x["form_count_difference"],3)
        self.assertAlmostEqual(x["smoothed_form_difference"],5/8-2/5)
        swapped={GAP:-40}
        for k,v in row.items():
            if k.startswith("home_"):
                if k!=GAP:
                    swapped["away_"+k[5:]]=v
            else:
                swapped["home_"+k[5:]]=v
        np.testing.assert_allclose(list(predictors(swapped).values()),-np.array(list(x.values())))
        row.update(away_form5_n=0,away_form5_mean="",away_form5_scores="")
        self.assertAlmostEqual(predictors(row)["form_mean_difference"],.7-.5)
        self.assertAlmostEqual(predictors(row)["smoothed_form_difference"],5/8-.5)
        row["away_form5_n"]=1
        with self.assertRaises(ValueError):
            predictors(row)

    def test_start_of_day_history(self):
        rows=read("bbl_economics_master_v2.csv")[:42]
        idx=36
        h,_=history(rows)
        before=predictors(history_inputs(rows[idx],h))
        altered=[r.copy() for r in rows]
        for r in altered:
            if r["date"]>=rows[idx]["date"]:
                r["winner"]=r["away_team"] if r["winner"]==r["home_team"] else r["home_team"]
        h2,_=history(altered)
        self.assertEqual(before,predictors(history_inputs(rows[idx],h2)))
        prefix,_=history(rows[:idx+1])
        self.assertEqual(before,predictors(history_inputs(rows[idx],prefix)))

    def test_chronological_masks(self):
        rows=read("bbl_economics_master_v2.csv")
        labels=[target(r) for r in rows]
        seasons=sorted({r["season"] for r in rows})
        all_eval=[]
        scored=[]
        for fold,p in partitions(rows,labels,fixed_rows("folds.csv")):
            j=fold+3
            for role,scope in (("train",seasons[2:j-1]),("validation",[seasons[j-1]]),
                               ("evaluation",[seasons[j]]),("scored",[seasons[j]])):
                expected=[i for i,r in enumerate(rows) if r["season"] in scope and
                          (role=="evaluation" or labels[i] is not None)]
                self.assertEqual(list(p[role]),expected)
            all_eval.extend(p["evaluation"])
            scored.extend(p["scored"])
        self.assertEqual(len(set(all_eval)),548)
        self.assertEqual(len(set(scored)),531)

    def test_frozen_scaling_and_refit(self):
        x=np.array([[1.,2.],[3.,2.],[11.,4.],[30.,9.]])
        parts={"train":np.array([0,1]),"validation":np.array([2]),"evaluation":np.array([3])}
        scaler,train,val=standardized_split(x,parts)
        np.testing.assert_equal(scaler.constant,[False,True])
        np.testing.assert_allclose(train,[[-1,0],[1,0]])
        np.testing.assert_allclose(val,[[9,0]])
        adversary=x.copy()
        adversary[2:]*=1e9
        other,z,_=standardized_split(adversary,parts)
        np.testing.assert_equal(other.center,scaler.center)
        np.testing.assert_equal(train,z)
        refit,z,_=standardized_split(x,parts,refit=True)
        np.testing.assert_allclose(refit.center,x[:3].mean(axis=0))
        np.testing.assert_allclose(refit.scale,x[:3].std(axis=0))
        x[3]*=1e12
        np.testing.assert_equal(z,standardized_split(x,parts,refit=True)[1])

    def test_gradient_and_penalty(self):
        x=np.array([[-1.,2.],[2.,3.],[1.,0.]])
        y=np.array([0.,1.,0.])
        beta=np.array([1.3,-.5,.2])
        value,grad=objective(beta,x,y,.1)
        numerical=[]
        for step in np.eye(3)*1e-6:
            numerical.append((objective(beta+step,x,y,.1)[0]-objective(beta-step,x,y,.1)[0])/2e-6)
        np.testing.assert_allclose(grad,numerical,atol=1e-9)
        unpenalized,g0=objective(beta,x,y,0.)
        self.assertAlmostEqual(value-unpenalized,.05*sum(beta[1:]**2))
        np.testing.assert_allclose(grad-g0,[0.,-.05,.02])

    def test_synthetic_solver(self):
        x=np.empty((4,0))
        y=np.array([0,1,1,1])
        result=fit_ridge(x,y,1.)
        self.assertAlmostEqual(result.x[0],np.log(3),places=6)
        self.assertAlmostEqual(probabilities(result.x,x)[0][0],.75,places=7)
        x=np.array([[-2.],[-1.],[1.],[2.]])
        y=np.array([0,0,1,1])
        fit=fit_ridge(x,y,.01)
        self.assertGreater(fit.x[1],0)
        self.assertLessEqual(np.max(np.abs(fit.jac)),1e-8)
        home,away=probabilities(fit.x,x)
        self.assertTrue(np.all((home>0)&(home<1)&(away>0)&(away<1)))
        np.testing.assert_allclose(home+away,1.)
        with self.assertRaisesRegex(RuntimeError,"BFGS status"):
            fit_ridge(x,y,.01,maxiter=0)
        beta=np.array([0.,1000.])
        loss,grad=objective(beta,x,1-y,.1)
        self.assertTrue(np.isfinite(loss) and np.isfinite(grad).all())
        self.assertTrue(np.isfinite(probabilities(beta,x)).all())
