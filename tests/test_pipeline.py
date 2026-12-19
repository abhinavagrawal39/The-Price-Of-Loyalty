import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from common import read, key, venue
from extract_attendance import date
from feature_engineering import engineer


class ResearchChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=read("bbl_economics_dataset.csv")
        cls.merged=read("merged.csv")

    def test_complete_fixture_inventory(self):
        counts=[31,35,35,35,35,35,43,59,61,61,61,61,44,44,44]
        self.assertEqual(sorted(Counter(r["season"] for r in self.rows).items()),
                         [(f"{y}-{(y+1)%100:02}",n) for y,n in enumerate(counts,2011)])
        self.assertEqual(len(self.rows),len({key(r) for r in self.rows}))
        self.assertEqual(sum(bool(r["cricsheet_id"]) for r in self.rows),662)

    def test_identifiable_gates(self):
        jan=[r for r in self.rows if r["date"]=="2026-01-04"]
        self.assertEqual({r["venue"]:int(r["attendance"]) for r in jan},
                         {"Melbourne Cricket Ground":68124,"Perth Stadium":37643})
        for r in jan:
            self.assertIn("cricket.com.au",r["attendance_source_url"])

    def test_shared_gates_zero_and_no_play(self):
        derby=next(r for r in self.rows if r["date"]=="2016-01-02" and r["venue"]=="Melbourne Cricket Ground")
        self.assertEqual((derby["attendance"],derby["wbbl_same_ground"],derby["analysis_eligible"]),("80883","1","0"))
        closed=next(r for r in self.rows if r["date"]=="2021-01-14")
        self.assertEqual((closed["attendance"],closed["closed_event"]),("0","1"))
        unused=[r for r in self.rows if r["no_play"]=="1"]
        self.assertTrue(any(r["attendance"]=="5164" for r in unused))
        self.assertTrue(any(r["attendance"]=="" for r in unused))

    def test_conflicts(self):
        disputed=next(r for r in self.rows if r["date"]=="2025-12-14")
        self.assertEqual((disputed["attendance_status"],disputed["attendance"]),("conflict",""))
        final=next(r for r in self.rows if r["date"]=="2013-01-19")
        self.assertEqual((final["conflicting_counts"],final["attendance"]),("1","18517"))

    def test_prefix_and_current_outcome_invariance(self):
        pre=[k for k in self.rows[0] if k.startswith(("home_","away_")) or k=="competitive_uncertainty"]
        i=next(i for i,r in enumerate(self.merged) if r["home_team"]=="Perth Scorchers" and r["date"]>"2022-02")
        changed=[r.copy() for r in self.merged[:i+1]]
        changed[i]["winner"]=next(t for t in (changed[i]["team1"],changed[i]["team2"]) if t!=changed[i]["winner"])
        changed[i]["attendance"]="1"
        alt=list(engineer(changed))[-1]
        self.assertEqual([str(alt[k]) for k in pre],[self.rows[i][k] for k in pre])

    def test_prior_identity_sign_and_reset(self):
        hist={}
        for r in self.rows:
            for side in ("home","away"):
                t=r[side+"_team"]
                last=hist.get((r["season"],t))
                self.assertEqual(r[side+"_previous_match_id"],last["match_id"] if last else "")
                if last and last["winner"]:
                    prevside="home" if last["home_team"]==t else "away"
                    s=int(last["winner"]==t)-float(last[prevside+"_win_probability"])
                    self.assertAlmostEqual(float(r[side+"_previous_surprise"]),s,places=7)
                    self.assertAlmostEqual(float(r[side+"_positive_surprise"])-float(r[side+"_negative_surprise"]),s,places=7)
                else:
                    self.assertEqual(r[side+"_previous_surprise"],"")
                hist[r["season"],t]=r

    def test_aliases_dates_and_team_order(self):
        self.assertEqual(venue("Spotless Stadium"),venue("ENGIE Stadium, Sydney"))
        self.assertNotEqual(venue("WACA Ground"),venue("Perth Stadium"))
        self.assertEqual(date("{{anchor|match1}} 5 January",2012),"2013-01-05")
        self.assertEqual(key(dict(date="d",team1="A",team2="B")),key(dict(date="d",team1="B",team2="A")))


if __name__=="__main__":
    unittest.main()

