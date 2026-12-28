"""Synthetic checks independent of the sign of the BBL estimate."""
from itertools import product
from pathlib import Path
import sys
import unittest
import csv
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from phase_6_1 import Bootstrap, covariance, direct, invert, restricted, solve, tail_count


class SmallClusterInference(unittest.TestCase):
    def setUp(self):
        rng=np.random.default_rng(15)
        self.groups=np.repeat(np.arange(4),5)
        self.x=np.column_stack((np.ones(20),rng.normal(size=(20,2))))
        self.y=self.x@np.array([1.,-.3,.6])+rng.normal(size=20)

    def test_restricted_enumeration(self):
        x,y,g=self.x,self.y,self.groups
        boot=Bootstrap(x,y,g)
        bread=np.linalg.inv(x.T@x)
        scale=4/3*19/17
        beta=bread@x.T@y
        def sandwich(res):
            meat=sum(np.outer(x[g==k].T@res[g==k],x[g==k].T@res[g==k]) for k in range(4))
            return scale*bread@meat@bread
        np.testing.assert_allclose(covariance(np.linalg.pinv(x),y-x@beta,g),sandwich(y-x@beta))
        for null in (0.,.25,-.8):
            restricted_beta=beta-bread[:,-1]*(beta[-1]-null)/bread[-1,-1]
            self.assertAlmostEqual(restricted_beta[-1],null)
            f,e=restricted(x,y,null)
            np.testing.assert_allclose(f,x@restricted_beta)
            ts=[]
            for signs in product((-1,1),repeat=4):
                ys=f+e*np.asarray(signs)[g]
                b=bread@x.T@ys
                ts.append((b[-1]-null)/np.sqrt(sandwich(ys-x@b)[-1,-1]))
            np.testing.assert_allclose(direct(x,y,g,null),ts)
            np.testing.assert_allclose(boot.stats(null),ts)
            np.testing.assert_allclose(ts,-np.array(ts)[::-1])
            cutoff=abs((beta[-1]-null)/boot.se)
            self.assertEqual(boot.count(null),sum(abs(v)>=cutoff-1e-12 for v in ts))
        self.assertEqual(tail_count([1.,-1+1e-13,0.],1.),2)

    def test_inversion_and_degeneracy(self):
        result=invert(np.linspace(-4,4,40),lambda q: abs(q)<=1 or q>=2)
        np.testing.assert_allclose(result,[[-1,1],[2,4]],atol=1e-8)
        self.assertEqual(invert([0.,1.],lambda _:False),[])
        with self.assertRaises(ValueError):
            Bootstrap(self.x,np.ones(20),self.groups)
        with self.assertRaises(ValueError):
            solve(np.column_stack((self.x,self.x[:,1])),self.y)
        with self.assertRaises(ValueError):
            covariance(np.linalg.pinv(self.x),self.y,np.zeros(20))
        with self.assertRaises(ValueError):
            tail_count([np.nan],0.)

    def test_disappearing_categories(self):
        from phase_5 import construct, matrix
        rows,_,_=construct()
        for club in {r["home_team"] for r in rows}:
            keep=[r for r in rows if r["home_team"]!=club]
            names,x=matrix(keep,"legacy",3)
            self.assertEqual(names[-1],"interaction")
            self.assertEqual(np.linalg.matrix_rank(x),len(names))
            self.assertLess(len(names),39)
            # Partial regression independently identifies the retained slope.
            y=np.array([r["log_attendance"] for r in keep])
            q,_=np.linalg.qr(x[:,:-1])
            z=x[:,-1]-q@(q.T@x[:,-1])
            self.assertAlmostEqual(z@y/(z@z),solve(x,y)[-1])

    def test_unequal_clusters_and_statistic_ties(self):
        g=np.repeat(np.arange(4),[2,4,6,8])
        boot=Bootstrap(self.x,self.y,g)
        for null in [0.,.3125,boot.estimate]:
            stats=direct(self.x,self.y,g,null)
            np.testing.assert_allclose(boot.stats(null),stats,atol=1e-12)
            self.assertEqual(boot.count(null),tail_count(stats,(boot.estimate-null)/boot.se))
        self.assertEqual(tail_count([-10.,10.-1e-10,10.-1e-7],10.),2)

    def test_inversion_grid_edges(self):
        self.assertEqual(invert([-1.,0.,1.],lambda q:q<=0),[(-1.,0.)])
        self.assertEqual(invert([-1.,0.,1.],lambda q:q==0),[(0.,0.)])
        for grid in ([],[1.],[2.,1.],[1.,1.],[0.,np.inf],[np.nan,1.],[[1.,2.]]):
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                invert(grid,lambda q:True)
        for tol in (0,-1,np.nan,np.inf):
            with self.assertRaises(ValueError):
                invert([0.,1.],lambda q:True,tol)

    def test_checkpoint_exports(self):
        import phase_6_1
        from phase_5 import matrix, report_rows
        rows=report_rows("phase_5/primary.csv")
        for r in rows:
            for key in ("win","legacy_centered","legacy_interaction"):
                r[key]=float(r[key])
        _,x=matrix(rows,"legacy",3)
        y=np.array([float(r["log_attendance"]) for r in rows])
        coef=np.linalg.lstsq(x,y,rcond=None)[0]
        errors=y-x@coef
        q,_=np.linalg.qr(x)
        h=(q*q).sum(axis=1)
        z=q[:,-1]  # Last orthonormal column is the normalized residualized interaction.
        clubs=np.array([r["home_team"] for r in rows])
        seasons=np.array([r["season"] for r in rows])
        with TemporaryDirectory() as tmp, patch.object(phase_6_1,"OUT",Path(tmp)):
            phase_6_1.main()
            def exported(name):
                with (Path(tmp)/(name+".csv")).open(newline="") as f:
                    return list(csv.DictReader(f))
            inference={r["method"]:r for r in exported("inference")}
            changes=[]
            for row in exported("franchises"):
                mask=clubs==row["club"]
                # The interaction remains identified in the column space after a venue disappears.
                deleted,_,rank,_=np.linalg.lstsq(x[~mask],y[~mask],rcond=None)
                self.assertEqual(rank,int(row["deletion_rank"]))
                self.assertAlmostEqual(deleted[-1],float(row["delete_estimate"]))
                self.assertAlmostEqual(h[mask].sum(),float(row["leverage"]))
                self.assertAlmostEqual(z[mask]@z[mask],float(row["partial_leverage"]))
                changes.append(deleted[-1]-coef[-1])
            self.assertAlmostEqual(np.linalg.norm(changes)*np.sqrt(7/8),float(inference["Home CV3"]["se"]))
            bread=np.linalg.inv(x.T@x)
            scores=[bread[-1]@x[seasons==s].T@errors[seasons==s] for s in set(seasons)]
            n,k=x.shape
            g=len(scores)
            season_se=np.linalg.norm(scores)*np.sqrt(g/(g-1)*(n-1)/(n-k))
            self.assertAlmostEqual(season_se,float(inference["Season CRV1"]["se"]))
            self.assertEqual(int(inference["Season CRV1"]["df"]),g-1)
            intervals=exported("confidence_set")
            self.assertEqual(len(intervals),1)
            checks={float(r["null"]):int(r["direct_count"]) for r in exported("verification")}
            self.assertEqual(checks[0.],20)
            for edge,direction in (("lower",-1),("upper",1)):
                bound=float(intervals[0][edge])
                self.assertGreater(checks[bound]/256,.05)
                self.assertGreater(checks[bound-direction*1e-7]/256,.05)
                self.assertLessEqual(checks[bound+direction*1e-7]/256,.05)
            for name in ("p_curve","verification","inference","franchises","confidence_set"):
                actual=exported(name)
                archived=report_rows("phase_6_1/"+name+".csv")
                self.assertEqual(len(actual),len(archived))
                for row,old in zip(actual,archived):
                    for key,value in old.items():
                        try:
                            number=float(value)
                        except ValueError:
                            self.assertEqual(value,row[key])
                        else:
                            self.assertAlmostEqual(number,float(row[key]),places=8)
            for name in ("inversion","deletions"):
                self.assertTrue((Path(tmp)/(name+".pdf")).read_bytes().startswith(b"%PDF"))
