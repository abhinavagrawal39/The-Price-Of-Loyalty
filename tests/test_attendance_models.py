"""Independent checks using released S1 fields and the Phase 2.2 design."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from common import read
from phase_2_2 import design
from phase_5 import construct, fit, matrix, report_rows


class AttendanceModels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.primary,cls.common,cls.audit=construct()
        cls.release={r["match_id"]:r for r in read("bbl_primary_analysis_sample.csv")}

    def test_lag_join_and_exposures(self):
        master=read("bbl_economics_master_v2.csv")
        forecasts={r["match_id"]:r for r in report_rows("phase_4_2/predictions.csv")}
        matched={r["match_id"]:r for r in self.common}
        self.assertEqual(len(self.primary),355)
        self.assertEqual(len(matched),264)
        for row in self.primary:
            club=row["home_team"]
            prior=max((r for r in master if r["date"]<row["date"] and r["season"]==row["season"]
                       and club in (r["home_team"],r["away_team"])),key=lambda r:r["date"])
            self.assertEqual(row["previous_id"],prior["match_id"])
            self.assertEqual(row["win"],int(prior["winner"]==club))
            self.assertFalse(prior["regulation_tie"]=="1")
            pred=forecasts.get(prior["match_id"])
            self.assertEqual(pred is not None,row["match_id"] in matched)
            if pred:
                for method in ("partial","elo","raw","smoothed","legacy"):
                    ph=float(pred[method])
                    q=ph if prior["home_team"]==club else 1-ph
                    m=matched[row["match_id"]]
                    for key,value in (("q",q),("centered",q-.5),("surprise",row["win"]-q),
                                      ("interaction",row["win"]*(q-.5))):
                        self.assertAlmostEqual(m[method+"_"+key],value)

    def test_design_coefficients_crv1_contrasts(self):
        rows=self.primary
        s1=[self.release[r["match_id"]] for r in rows]
        old=design(s1)
        # Phase 2.2 places W, c and W*c before the three added scheduling controls.
        reordered=np.column_stack((old[:,:-6],old[:,-3:],old[:,-6:-3]))
        y=np.log([int(r["attendance"]) for r in s1])
        clubs=np.array([r["home_team"] for r in s1])
        for model,k in ((1,36),(2,38),(3,39)):
            x=reordered[:,:k]
            names,actual=matrix(rows,"legacy",model)
            np.testing.assert_allclose(actual,x)
            beta=np.linalg.solve(x.T@x,x.T@y)
            residual=y-x@beta
            scores=np.array([x[clubs==g].T@residual[clubs==g] for g in sorted(set(clubs))])
            bread=np.linalg.inv(x.T@x)
            cov=bread@scores.T@scores@bread*(8/7)*(354/(355-k))
            summary,coef,diag,contrasts,_=fit(rows,"S1","legacy",model)
            np.testing.assert_allclose([r["estimate"] for r in coef],beta,atol=1e-9)
            np.testing.assert_allclose([r["crv1_se"] for r in coef],np.sqrt(np.diag(cov)),atol=1e-9)
            self.assertEqual(summary["residual_df"],355-k)
            self.assertAlmostEqual(sum(r["leverage"] for r in diag),k)
            for r in contrasts:
                a=x[0].copy()
                b=a.copy()
                a[-3:]=[1,r["p"]-.5,r["p"]-.5]
                b[-3:]=[0,r["p"]-.5,0]
                self.assertAlmostEqual(100*(np.exp(a@beta)/np.exp(b@beta)-1),r["percent"])
                self.assertAlmostEqual(np.sqrt((a-b)@cov@(a-b)),r["crv1_se"])
