"""Record-by-record release checks and targeted synthetic counterfactuals."""
import hashlib,math,unittest,sys,json
from collections import Counter,defaultdict
from pathlib import Path
from zipfile import ZipFile
from datetime import datetime
from statistics import mean
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from common import *
from v2_history import history
from v2_performance import balls,innings_stats
from v2_fixtures import local_time
from v2_build import samples


class V2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=read("bbl_economics_master_v2.csv")
        cls.h=read("team_match_history.csv")
        cls.idx={(v["match_id"],v["team_id"]):v for v in cls.h}
        cls.orig={r["match_id"]:r for r in read("bbl_economics_dataset_v1_preserved.csv")}

    def test_universe_and_duplicates(self):
        self.assertEqual(len(self.m),len(self.orig))
        self.assertEqual(len({key(r) for r in self.m}),len(self.m))
        self.assertEqual(len(self.idx),len(self.m)*2)
        self.assertEqual({r["match_id"] for r in self.m},set(self.orig))
        self.assertEqual(self.m,sorted(self.m,key=lambda r:(r["date"],r["match_id"])))
        for r in self.m:
            self.assertEqual({r["home_team"],r["away_team"]},set(key(r)[1]))
            for t in key(r)[1]:
                self.assertIn(t,TEAMS)
                self.assertIn(self.idx[r["match_id"],t]["opponent_id"],set(key(r)[1])-{t})
            self.assertLessEqual(int(r["season"][:4]),2025)

    def test_ratings_history_lags_and_signs(self):
        rating=defaultdict(lambda:1500.)
        seasonhist=defaultdict(list)
        for r in self.m:
            a,b=r["home_team"],r["away_team"]
            p=1/(1+10**((rating[b]-rating[a])/400))
            self.assertAlmostEqual(float(r["home_win_probability_legacy"]),p)
            self.assertAlmostEqual(float(r["away_win_probability_legacy"]),1-p)
            for side,t,prob in (("home",a,p),("away",b,1-p)):
                v=self.idx[r["match_id"],t]
                score=int(r["winner"]==t) if r["winner"] else 0.5 if r["result_status"]=="tie" else None
                self.assertAlmostEqual(float(v["pre_match_elo"]),rating[t])
                self.assertGreater(prob,0);self.assertLess(prob,1)
                rating[t]+=20*(score-prob) if score is not None else 0
                self.assertAlmostEqual(float(v["post_match_elo"]),rating[t])
                hist=seasonhist[r["season"],t]
                last=hist[-1] if hist else None
                complete=[e for e in hist if e["match_score"]!=""]
                self.assertEqual(v["previous_completed_fixture_id"],complete[-1]["match_id"] if complete else "")
                self.assertEqual(v["previous_fixture_id"],last["match_id"] if last else "")
                if last:
                    self.assertLess(last["local_match_date"],r["date"])
                    q=float(last["pre_match_win_probability"])
                    self.assertAlmostEqual(float(r[side+"_previous_win_probability_legacy"]),q)
                    if last["match_score"] in ("1","0") and last["tie_indicator"]!="1":
                        y=int(last["match_score"])
                        self.assertAlmostEqual(float(r[side+"_previous_signed_surprise_legacy"]),y-q)
                        self.assertAlmostEqual(float(r[side+"_previous_result_probability_interaction_legacy"]),y*(q-.5))
                        self.assertAlmostEqual(float(r[side+"_previous_positive_surprise_legacy"])-float(r[side+"_previous_negative_surprise_legacy"]),y-q)
                for n in (3,5,10):
                    self.assertEqual(int(v[f"form{n}_n"]),min(n,len(complete)))
                    if complete:self.assertAlmostEqual(float(v[f"form{n}_mean"]),mean(float(e["match_score"]) for e in complete[-n:]))
                hist.append(v)

    def test_information_cutoffs_and_future_invariance(self):
        ids=self.m[:61]
        changed=[r.copy() for r in ids]
        r=changed[-1]
        r["winner"]=r["away_team"] if r["winner"]!=r["away_team"] else r["home_team"]
        r["attendance"]="99999"
        alt,snap=history(changed)
        for t in (r["home_team"],r["away_team"]):
            a=alt[r["match_id"],t];b=self.idx[r["match_id"],t]
            for k in ("pre_match_elo","pre_match_win_probability","form5_mean","head_to_head_n","ew_form"):
                self.assertEqual(str(a[k]) if a[k] is not None else "",b[k])
        for x in ids:
            prev=x["home_previous_match_date"]
            if prev:
                self.assertAlmostEqual(float(x["state_a_upcoming_opponent_elo_legacy"]),snap[prev][x["away_team"]])
        matrix=read("probability_model_features.csv")
        self.assertTrue(all(k not in matrix[0] for k in ("attendance","occupancy_rate","winner","post_match_elo","runs_scored","result_status","team1")))
        splits=read("chronological_splits.csv")
        for f in {v["fold"] for v in splits}:
            g=[v for v in splits if v["fold"]==f]
            self.assertLess(max(v["season"] for v in g if v["role"]=="train"),min(v["season"] for v in g if v["role"]=="validation"))
            self.assertLess(max(v["season"] for v in g if v["role"]=="validation"),min(v["season"] for v in g if v["role"]=="evaluation"))

    def test_attendance_and_historical_cases(self):
        old=read("attendance_ledger.csv");new=read("attendance_ledger_v2.csv")
        self.assertEqual(old,[{k:r[k] for k in old[0]} for r in new[:len(old)]])
        for r in self.m:
            if r["attendance"]!="":
                self.assertTrue(any(o["match_id"]==r["match_id"] and o["attendance"]==r["attendance"] and o["source_url"]==r["attendance_source_url"] for o in new))
            if r["occupancy_rate"]:
                self.assertAlmostEqual(float(r["occupancy_rate"]),int(r["attendance"])/int(r["capacity_value"]))
            if r["closed_event"]=="1":self.assertEqual(r["attendance"],"0")
            if r["attendance"]=="":self.assertEqual(r["attendance_status"],"missing")
        self.assertEqual(len([r for r in new if r["link_status"]=="unmatched"]),3)
        case=next(r for r in self.m if r["date"]=="2025-12-14")
        self.assertEqual(case["attendance"],"26823")
        self.assertEqual(self.orig[case["match_id"]]["attendance_status"],"conflict")

    def test_sample_rules(self):
        for r in self.m:
            self.assertEqual(r["S0"],self.orig[r["match_id"]]["analysis_eligible"])
            for n in range(1,12):
                self.assertEqual(r[f"S{n}"]=="1",not bool(r[f"S{n}_reasons"]))
            binary=r["home_previous_match_score"] in ("0","1") and r["home_previous_regulation_tie"]!="1"
            use=bool(r["cricsheet_id"] and float(r["attendance"] or 0)>0 and binary and r["home_previous_win_probability_legacy"] and r["usual_home"]=="1" and r["playoff"]=="0" and r["pandemic"]=="0" and r["potential_shared_admission"]=="0")
            self.assertEqual(use,r["S1"]=="1")
            if r["S4"]=="1":self.assertTrue(0<=float(r["occupancy_rate"])<.95)
            if r["S11"]=="1":self.assertTrue(all(r[k]!="" for k in ("tmax_c","tmin_c","rainfall_mm")))
        self.assertTrue(any(r["S1"]=="1" and not r["winner"] for r in self.m))
        self.assertTrue(any(r["S9"]=="1" and r["S1"]=="0" for r in self.m))

    def test_regulation_innings_and_balls(self):
        self.assertEqual(balls(19.4),118)
        with self.assertRaises(ValueError):balls(19.6)
        def delivery(n,extra=None):
            return dict(runs=dict(total=n,batter=0,extras=n),extras=extra or {})
        inn=dict(overs=[dict(deliveries=[delivery(1,{"wides":1}),delivery(1,{"noballs":1}),delivery(0)])],penalty_runs={"post":5})
        self.assertEqual(innings_stats(inn)["legal_balls"],1)
        self.assertEqual(innings_stats(inn)["runs"],7)
        pf=read("match_performance_features.csv")
        self.assertEqual(len(pf),2*sum(bool(r["cricsheet_id"]) for r in self.m))
        idx={(p["match_id"],p["team_id"]):p for p in pf}
        with ZipFile(RAW/"bbl_male_json.zip") as z:
            for r in self.m:
                if not r["cricsheet_id"]:continue
                d=json.loads(z.read(r["cricsheet_id"]+".json"))
                for inn in d.get("innings",[]):
                    if inn.get("super_over"):continue
                    p=idx[r["match_id"],inn["team"]]
                    totals=[b for o in inn["overs"] for b in o["deliveries"]]
                    self.assertEqual(int(p["legal_balls_faced"]),len(totals)-sum(bool(set(("noballs","wides")).intersection(b.get("extras",{}))) for b in totals))
                    self.assertEqual(int(p["runs_scored"]),sum(b["runs"]["total"] for b in totals)+sum(inn.get("penalty_runs",{}).values()))
                    self.assertEqual(p["rain_adjusted"]=="1",d["info"]["outcome"].get("method")=="D/L")
                    self.assertEqual(p["super_over"]=="1",any(i.get("super_over") for i in d["innings"]))
        self.assertTrue(any(r["no_play"]=="1" and not r["cricsheet_id"] for r in self.m))

    def test_time_capacity_and_weather(self):
        self.assertEqual(local_time("19:15",2025,"2025-12-14","Australia/Perth")[0],"2025-12-14T16:15:00+08:00")
        self.assertEqual(local_time("19:15",2013,"2013-12-14","Australia/Perth"),(None,None))
        for r in self.m:
            if r["scheduled_start_local"]:
                local=datetime.fromisoformat(r["scheduled_start_local"])
                self.assertEqual(local.date().isoformat(),r["date"])
                self.assertEqual(local,datetime.fromisoformat(r["scheduled_start_utc"]))
            if r["weather_observation_date"]:
                self.assertEqual(r["weather_observation_date"],r["date"])
                self.assertLessEqual(float(r["station_distance_km"]),50)
            if r["rainfall_mm"]:self.assertGreaterEqual(float(r["rainfall_mm"]),0)

    def test_all_legacy_form_and_calendar_features(self):
        for old in self.orig.values():
            self.assertEqual(int(old["weekend"]),datetime.fromisoformat(old["date"]).weekday()>=5)
            self.assertEqual(int(old["rivalry"]),old["home_team"].split()[0]==old["away_team"].split()[0])
            for side in ("home","away"):
                h=self.idx[old["match_id"],old[side+"_team"]]
                for suffix,new in (("winning_streak","winning_streak"),("losing_streak","losing_streak"),("previous_match_id","previous_fixture_id"),("days_since_previous","days_since_previous_fixture")):
                    self.assertEqual(old[side+"_"+suffix],h[new])
                for suffix,new in (("recent_form","form5_mean"),("elo","pre_match_elo"),("win_probability","pre_match_win_probability")):
                    if h[new]:self.assertAlmostEqual(float(old[side+"_"+suffix]),float(h[new]),delta=1e-6)
                    else:self.assertFalse(old[side+"_"+suffix])
                p=float(h["pre_match_win_probability"])
                self.assertAlmostEqual(float(old["competitive_uncertainty"]),4*p*(1-p))
                prev=self.idx.get((h["previous_fixture_id"],h["team_id"]))
                if prev:
                    y=prev["match_score"]
                    expected={"1":"win","0":"loss","0.5":"tie"}.get(y,prev["result_status"])
                    self.assertEqual(old[side+"_previous_result"],expected)
                    if y:
                        surprise=float(y)-float(prev["pre_match_win_probability"])
                        for suffix,value in (("previous_surprise",surprise),("positive_surprise",max(surprise,0)),("negative_surprise",max(-surprise,0))):
                            self.assertAlmostEqual(float(old[side+"_"+suffix]),value)

