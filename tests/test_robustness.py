"""Independent fixture joins and partial-regression checks of the Phase 6.2 exports."""
import csv
from datetime import date
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from scipy.stats import t

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import phase_6_2 as robust
from common import RAW, read
from phase_5 import CONTROLS, report_rows


class Robustness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.master=read("bbl_economics_master_v2.csv")
        cls.sets=robust.membership(cls.master)
        cls.groups=robust.prepare(cls.master,cls.sets)
        cls.audit={r["match_id"]:r for r in robust.calendar_audit(cls.groups["S1"])}

    def test_sample_ids_and_completed_history(self):
        sets=self.sets
        for i,count in enumerate((343,355,355,228,228,370,369,290,243,363,344,324)):
            self.assertEqual(len(sets[f"S{i}"]),count)
        self.assertEqual(sets["S1"],sets["S2"])
        self.assertEqual(sets["S3"],sets["S4"])
        self.assertEqual(len(sets["S0"] & sets["S1"]),340)
        self.assertTrue(sets["S1"] < sets["S9"])
        self.assertFalse((sets["S5"]-sets["S1"]) & (sets["S6"]-sets["S1"]))
        primary=self.groups["S1"]
        self.assertEqual(sets["S7"],{r["match_id"] for r in primary if .35<=r["legacy_q"]<=.65})
        self.assertEqual(sets["S8"],{r["match_id"] for r in primary if r["home_previous_home_or_away"]=="away"})
        self.assertEqual(sets["S11"],{r["match_id"] for r in primary if all(r[key]!="" and np.isfinite(float(r[key]))
                                                                           for key in robust.WEATHER)})
        self.assertEqual(sets["S3"],{r["match_id"] for r in primary if r["capacity_value"] and
                                     0<int(r["attendance"])<=float(r["capacity_value"])})
        for r in self.groups["S9"]:
            club=r["home_team"]
            completed=[m for m in self.master if m["season"]==r["season"] and m["date"]<r["date"]
                       and club in (m["home_team"],m["away_team"]) and (m["winner"] or m["result_status"]=="tie")]
            prev=max(completed,key=lambda m:(m["date"],m["match_id"]))
            side="home" if prev["home_team"]==club else "away"
            prob=float(prev["home_win_probability_legacy"])
            if side=="away":
                prob=1-prob
            win=int(prev["winner"]==club)
            self.assertEqual(prev["match_id"],r["previous_id"])
            self.assertEqual(win,r["win"])
            self.assertAlmostEqual(prob,r["legacy_q"])
            self.assertAlmostEqual(win*(prob-.5),r["legacy_interaction"])
            days=(date.fromisoformat(r["date"])-date.fromisoformat(prev["date"])).days
            self.assertEqual(days,r["home_days_since_previous_fixture"])
            self.assertEqual(r["previous_id"]==r["home_previous_match_id"],r["match_id"] in sets["S1"])

    def test_state_a_and_calendar_evidence(self):
        hist=read("team_match_history.csv")
        with (RAW/"v2"/"published_schedules.csv").open(newline="") as f:
            published=list(csv.DictReader(f))
        for r in self.groups["S1"]:
            day=r["home_previous_match_date"]
            for term,team in zip(robust.STATE,(r["home_team"],r["away_team"])):
                earlier=[m for m in hist if m["team_id"]==team and m["local_match_date"]<day]
                rating=float(max(earlier,key=lambda m:m["local_match_date"])["post_match_elo"]) if earlier else 1500.
                self.assertAlmostEqual(float(r[term]),rating)
            evidence=any(m["publication_date"]<day and m["date"]==r["date"]
                         and {m["club"],m["opponent"]}=={r["home_team"],r["away_team"]} for m in published)
            self.assertEqual(evidence,r["state_a_matchup_basis"].startswith("published"))
        audit=self.audit
        changes={k for k,r in audit.items() if r["alternative"]!="" and r["original"]!=r["alternative"]}
        self.assertEqual(changes,{"756757","1195589","1324646","1386113","1443073","1493254"})
        for k in changes:
            r=audit[k]
            self.assertEqual((r["state"],r["date"][5:],r["classification"],r["original"],r["alternative"]),
                             ("SA","12-31","part-day",1,0))
            self.assertIn("gov-",r["evidence"])
        self.assertEqual(audit["1195626"]["alternative"],0)
        self.assertEqual(audit["1195627"]["alternative"],1)
        self.assertIn("observed",audit["1195628"]["classification"])
        self.assertEqual(audit["524927"]["alternative"],"")
        self.assertIn("Monday",audit["524927"]["audit_note"])

    def test_reproduce_and_reconstruct_every_fit(self):
        primary=self.groups["S1"]
        common=report_rows("phase_5/common.csv")
        with TemporaryDirectory() as tmp:
            directory=Path(tmp)
            robust.main(directory)
            for name in ("calendar_audit.csv","membership.csv","specifications.csv"):
                with (directory/name).open(encoding="utf8",newline="") as f:
                    exported=list(csv.DictReader(f))
                if name=="calendar_audit.csv":
                    self.assertCountEqual([r["match_id"] for r in exported],self.audit)
                    for r in exported:
                        expected=self.audit[r["match_id"]]
                        self.assertEqual(r["original"],str(expected["original"]))
                        self.assertEqual(r["alternative"],str(expected["alternative"]))
                    continue
                archived=report_rows("phase_6_2/"+name)
                self.assertEqual(len(exported),len(archived))
                for row,old in zip(exported,archived):
                    for key,value in old.items():
                        if name=="specifications.csv" and key not in ("identity_sha256","notes","reference","method","specification"):
                            self.assertAlmostEqual(float(value),float(row[key]),places=8)
                        else:
                            self.assertEqual(value,row[key])
            self.assertTrue((directory/"comparison.pdf").read_bytes().startswith(b"%PDF"))
            results={r["specification"]:r for r in exported}
        self.assertEqual(len(results),28)
        subsets={"Log occupancy":self.groups["S3"],"Prior run rates":self.groups["S10"],
                 "Observed weather":self.groups["S11"],"Sparse grounds omitted":[r for r in primary
                 if r["venue_id"] not in {"york-park","kardinia-park"}]}
        for name,row in results.items():
            with self.subTest(name=name):
                rows=subsets.get(name,self.groups.get(name,primary))
                if name.startswith("Forward "):
                    rows=common
                elif name.startswith("Government "):
                    rows=[r for r in primary if self.audit[r["match_id"]]["alternative"]!=""]
                elif name.startswith(("School ","Hour ")):
                    field="school_holiday" if name.startswith("School") else "start_hour_group"
                    rows=[r for r in primary if r[field]!=""]
                ids=sorted(r["match_id"] for r in rows)
                self.assertEqual(len(set(ids)),int(row["n"]))
                self.assertEqual(sha256("\n".join(ids).encode()).hexdigest(),row["identity_sha256"])
                # Build the nuisance span independently, then residualize both y and the interaction.
                factors=["home_team" if name=="Home franchise FE" else "venue_id","season","away_team"]
                if name=="Hour control":
                    factors.append("start_hour_group")
                columns=[np.ones(len(rows))]
                for factor in factors:
                    levels=sorted({r[factor] for r in rows})
                    columns.extend([[r[factor]==level for r in rows] for level in levels[1:]])
                controls=list(CONTROLS[:2] if name=="Reduced controls" else CONTROLS)
                controls.extend({"School control":["school_holiday"],"State A strength":robust.STATE,
                                 "Observed weather":robust.WEATHER,"Prior run rates":[robust.RR]}.get(name,[]))
                for key in controls:
                    if key=="public_holiday" and name=="Government full day":
                        columns.append([self.audit[r["match_id"]]["alternative"] for r in rows])
                    else:
                        columns.append([float(r[key]) for r in rows])
                w=np.array([int(r["win"]) for r in rows])
                p=np.array([float(r[row["method"]+"_q"]) for r in rows])
                nuisance=np.column_stack([*columns,w,p-.5])
                x=w*(p-.5)
                y=np.log([float(r["attendance"]) for r in rows])
                if name=="Log occupancy":
                    y-=np.log([float(r["capacity_value"]) for r in rows])
                basis,_=np.linalg.qr(nuisance)
                z=x-basis@(basis.T@x)
                b=z@y/(z@z)
                errors=y-basis@(basis.T@y)-z*b
                clusters=np.array([r["home_team"] for r in rows])
                scores=[z[clusters==c]@errors[clusters==c]/(z@z) for c in set(clusters)]
                n=len(x)
                rank=np.linalg.matrix_rank(np.column_stack([nuisance,x]))
                g=len(scores)
                se=np.linalg.norm(scores)*np.sqrt(g/(g-1)*(n-1)/(n-rank))
                self.assertEqual(rank,nuisance.shape[1]+1)
                self.assertEqual(rank,int(row["rank"]))
                self.assertEqual(g-1,int(row["cluster_df"]))
                self.assertAlmostEqual(b,float(row["interaction"]))
                self.assertAlmostEqual(se,float(row["crv1_se"]))
                self.assertAlmostEqual(b+t.ppf(.975,g-1)*se,float(row["hi95"]))
                ref=results[row["reference"]]
                self.assertAlmostEqual(b-float(ref["interaction"]),float(row["change"]))
                if int(ref["n"])==n:
                    self.assertEqual(ref["identity_sha256"],row["identity_sha256"])
