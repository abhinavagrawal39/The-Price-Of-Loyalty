"""Paired evaluation of two prespecified offseason retention rules."""
import csv
from collections import defaultdict
from itertools import groupby
from math import isclose
from statistics import mean, pstdev

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from common import ROOT, TEAMS, read
from phase_3_1 import OUTPUT as FIXED, metrics, replay, save, target

OUTPUT = ROOT / "reports" / "phase_3_2"
SETTINGS = (("full",20,0,1.), ("partial",20,0,.85))


def fixed_rows(name):
    with (FIXED / name).open(encoding="utf8",newline="") as stream:
        return list(csv.DictReader(stream))


def check_transitions(rows, predictions):
    """Check first appearances against prior closing vectors and every subsequent update."""
    transitions = []
    previous = None
    ordered = sorted(rows,key=lambda r:(r["date"],r["match_id"]))
    for season, fixtures in groupby(ordered,key=lambda r:r["season"]):
        opening = {}
        for model,_,_,retain in SETTINGS:
            old = previous[model] if previous else dict.fromkeys(TEAMS,1500.)
            center = mean(old.values())
            opening[model] = {club: retain*rating+(1-retain)*center for club,rating in old.items()}
            assert isclose(mean(opening[model].values()),center,rel_tol=0,abs_tol=1e-10)
        if previous:
            for club in TEAMS:
                transitions.append(dict(season=season, franchise=club,
                    full_close=previous["full"][club],full_open=opening["full"][club],
                    partial_close=previous["partial"][club],partial_open=opening["partial"][club]))
        current = {model:values.copy() for model,values in opening.items()}
        seen=set()
        for _, day_rows in groupby(fixtures,key=lambda r:r["date"]):
            pending=[]
            for r in day_rows:
                p=predictions[r["match_id"]]
                for side in ("home","away"):
                    club=r[side+"_team"]
                    seen.add(club)
                    for model,k,_,_ in SETTINGS:
                        assert isclose(p[side+"_rating_"+model],current[model][club],rel_tol=0,abs_tol=1e-9)
                        prob=p[model] if side=="home" else 1-p[model]
                        if r["winner"] or r["result_status"]=="tie":
                            score=int(club==r["winner"]) if r["winner"] else .5
                            pending.append((model,club,k*(score-prob)))
            for model,club,change in pending:
                current[model][club]+=change
        assert seen==set(TEAMS)
        previous=current
    return transitions


def plot_transitions(rows):
    fig,ax=plt.subplots(figsize=(9,4),layout="constrained")
    seasons=sorted({r["season"] for r in rows})
    for model,color,name in (("full","#145570","Full carry-over"),("partial","#ba592c","85% carry-over")):
        for i,season in enumerate(seasons):
            subset=[r for r in rows if r["season"]==season]
            spread=[pstdev(r[model+"_"+k] for r in subset) for k in ("close","open")]
            ax.plot([i-.24,i+.24],spread,marker="o",ms=3,color=color,label=name if i==0 else None)
    ax.set_xticks(range(len(seasons)),seasons,rotation=45,ha="right")
    ax.set(xlabel="Incoming season (left point: previous close; right point: opening)",
           ylabel="SD across eight clubs (Elo points)",title="Club rating dispersion at each offseason boundary")
    ax.spines[["right","top"]].set_visible(False)
    ax.legend(frameon=False)
    fig.savefig(OUTPUT/"transitions.pdf",metadata={"CreationDate":None})
    plt.close(fig)


def main():
    master=read("bbl_economics_master_v2.csv")
    predictions=replay(master,SETTINGS)
    transitions=check_transitions(master,predictions)
    reference={r["match_id"]:r for r in fixed_rows("predictions.csv")}
    folds={r["season"]:r["fold"] for r in fixed_rows("folds.csv") if r["role"]=="evaluation"}
    fixtures=[]
    groups=defaultdict(list)
    for r in master:
        mid=r["match_id"]
        p=predictions[mid]
        for side in ("home","away"):
            prob=p["full"] if side=="home" else 1-p["full"]
            assert abs(prob-float(r[side+"_win_probability_legacy"]))<1e-12
        if r["season"] not in folds:
            continue
        ref=reference[mid]
        assert ref["fold"]==folds[r["season"]] and ref["date"]==r["date"]
        assert abs(p["full"]-float(ref["legacy"]))<1e-12
        fixtures.append(dict(match_id=mid,fold=ref["fold"],season=r["season"],date=r["date"],
                             home_team=r["home_team"],away_team=r["away_team"],full=p["full"],partial=p["partial"]))
        y=target(r)
        if y is None:
            continue
        early=min(int(r[side+"_team_fixtures_before"]) for side in ("home","away"))<3
        for group in ("pooled",r["season"],"early" if early else "later","usual" if r["usual_home"]=="1" else "non-usual",
                      "pandemic" if r["pandemic"]=="1" else "non-pandemic"):
            groups[group].append((r["season"],p["full"],p["partial"],y))
    assert {r["match_id"] for r in fixtures}==set(reference)
    baseline={r["group"]:r for r in fixed_rows("metrics.csv") if r["model"]=="legacy"}
    scores=[]
    for group,obs in groups.items():
        changes=defaultdict(list)
        for season,a,b,y in obs:
            changes[season].append((b-y)**2-(a-y)**2)
        season_deltas=[mean(items) for items in changes.values()]
        rec=dict(group=group,n=len(obs),delta_brier=mean(d for items in changes.values() for d in items),
                 improved=sum(d<0 for d in season_deltas),tied=season_deltas.count(0),worse=sum(d>0 for d in season_deltas))
        for model,index in (("full",1),("partial",2)):
            summary=metrics([(row[index],row[3]) for row in obs])
            if model=="full":
                for key,v in summary.items():
                    assert abs(v-float(baseline[group][key]))<1e-12
            for key,v in summary.items():
                if key!="n":
                    rec[model+"_"+key]=v
        scores.append(rec)
    OUTPUT.mkdir(exist_ok=True)
    for name,rows in (("predictions.csv",fixtures),("metrics.csv",scores),("transitions.csv",transitions)):
        save(name,rows,OUTPUT)
    plot_transitions(transitions)
    print(f"{len(master)} replayed; {len(fixtures)} evaluation forecasts; {len(groups['pooled'])} scored; {len(transitions)} club transitions")


if __name__=="__main__":
    main()
