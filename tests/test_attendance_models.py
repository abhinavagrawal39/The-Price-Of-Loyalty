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

    def test_common_exports_in_temporary_directory(self):
        import csv
        from tempfile import TemporaryDirectory
        from phase_5 import main

        forward={r["match_id"]:r for r in report_rows("phase_4_2/predictions.csv")}
        with TemporaryDirectory() as tmp:
            out=Path(tmp)
            main(out)
            def exported(name):
                with (out/(name+".csv")).open(encoding="utf8",newline="") as f:
                    return list(csv.DictReader(f))
            rows=exported("common")
            common=[r for r in self.release.values() if r["home_previous_match_id"] in forward]
            self.assertEqual([r["match_id"] for r in rows],[r["match_id"] for r in common])
            base=design(common)
            # The earlier design places three exposures before its last three controls.
            controls=np.column_stack((base[:,:-6],base[:,-3:]))
            y=np.log([int(r["attendance"]) for r in common])
            w=np.array([int(r["home_previous_match_score"]) for r in common])
            comps={r["method"]:r for r in exported("expectation_comparison") if r["sample"]=="common"}
            all_diag=exported("residuals")
            contrasts=exported("contrasts")
            summaries={r["method"]:r for r in exported("regressions") if r["sample"]=="common"}
            for method in ("legacy","partial","candidate","elo","raw","smoothed"):
                q=[]
                for r in common:
                    previous=forward[r["home_previous_match_id"]]
                    if method=="candidate":
                        p=float(r["home_previous_win_probability_candidate"])
                    else:
                        p=float(previous[method])
                        if previous["away_team"]==r["home_team"]:
                            p=1-p
                    q.append(p)
                np.testing.assert_allclose(q,[float(r[method+"_q"]) for r in rows])
                centered=np.array(q)-.5
                x=np.column_stack((controls,w,centered,w*centered))
                Q,R=np.linalg.qr(x)
                beta=np.linalg.solve(R,Q.T@y)
                residual=y-x@beta
                clubs=np.array([r["home_team"] for r in common])
                scores=[np.linalg.solve(R,Q[clubs==club].T@residual[clubs==club]) for club in sorted(set(clubs))]
                g=len(scores)
                cov=np.asarray(scores).T@scores*(g/(g-1))*(len(y)-1)/(len(y)-len(beta))
                self.assertAlmostEqual(float(comps[method]["crv1_se"]),np.sqrt(cov[-1,-1]))
                cells=[r for r in contrasts if r["sample"]=="common" and r["method"]==method]
                self.assertCountEqual([float(r["p"]) for r in cells],[.35,.5,.65])
                for cell in cells:
                    v=np.zeros(len(beta))
                    v[-3:]=[1,0,float(cell["p"])-.5]
                    self.assertAlmostEqual(float(cell["log_difference"]),v@beta)
                    self.assertAlmostEqual(float(cell["crv1_se"]),np.sqrt(v@cov@v))
                    self.assertAlmostEqual(float(cell["percent"]),100*np.expm1(v@beta))
                h=np.sum(Q**2,axis=1)
                mse=residual@residual/(len(y)-len(beta))
                standardized=residual/np.sqrt(mse*(1-h))
                self.assertAlmostEqual(float(comps[method]["estimate"]),beta[-1])
                self.assertAlmostEqual(float(summaries[method]["r_squared"]),1-residual@residual/sum((y-y.mean())**2))
                diag=[r for r in all_diag if r["sample"]=="common" and r["method"]==method]
                self.assertEqual([r["match_id"] for r in diag],[r["match_id"] for r in common])
                for k,expected in (("residual",residual),("leverage",h),("standardized_residual",standardized),
                                   ("cooks_d",standardized**2*h/(len(beta)*(1-h)))):
                    np.testing.assert_allclose([float(r[k]) for r in diag],expected,atol=1e-9)
