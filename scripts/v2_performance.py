"""Regulation-innings measures in original units. Exclude super overs from aggregates."""
import json
from zipfile import ZipFile
from common import RAW,write


def balls(overs,bpo=6):
    whole,_,part=str(overs).partition(".")
    remainder=int(part or 0)
    if not 0<=remainder<bpo:raise ValueError(overs)
    return int(whole)*bpo+remainder


def innings_stats(inn):
    ds=[d for over in inn.get("overs",[]) for d in over["deliveries"]]
    extras=lambda d:d.get("extras",{})
    legal=lambda d:"wides" not in extras(d) and "noballs" not in extras(d)
    penalty=sum(inn.get("penalty_runs",{}).values())
    return dict(runs=sum(d["runs"]["total"] for d in ds)+penalty,
                extras=sum(d["runs"]["extras"] for d in ds)+penalty,
                wickets=sum(w["kind"]!="retired hurt" for d in ds for w in d.get("wickets",[])),
                legal_balls=sum(legal(d) for d in ds),dots=sum(legal(d) and d["runs"]["total"]==0 for d in ds),
                fours=sum(d["runs"]["batter"]==4 and not d["runs"].get("non_boundary",False) for d in ds),
                sixes=sum(d["runs"]["batter"]==6 and not d["runs"].get("non_boundary",False) for d in ds))


def extract(rows):
    out={}
    with ZipFile(RAW/"bbl_male_json.zip") as z:
        for file in ("LICENSE.txt","README.txt"):
            (RAW/("cricsheet_"+file)).write_bytes(z.read(file))
        for r in rows:
            if not r["cricsheet_id"]:continue
            data=json.loads(z.read(r["cricsheet_id"]+".json"))
            info=data["info"]
            inns=[i for i in data.get("innings",[]) if not i.get("super_over")]
            stats={i["team"]:innings_stats(i) for i in inns}
            bpo=info.get("balls_per_over",6)
            for t,opp in [(r["team1"],r["team2"]),(r["team2"],r["team1"])]:
                a,b=stats.get(t,{}),stats.get(opp,{})
                inn=next((i for i in inns if i["team"]==t),{})
                target=inn.get("target",{})
                rate=lambda s: bpo*s["runs"]/s["legal_balls"] if s.get("legal_balls") else None
                ra,rb=rate(a),rate(b)
                outcome=info["outcome"]
                target_balls=balls(target["overs"],bpo) if "overs" in target else None
                rec=dict(match_id=r["match_id"],team_id=t,runs_scored=a.get("runs"),runs_conceded=b.get("runs"),
                         wickets_lost=a.get("wickets"),wickets_taken=b.get("wickets"),legal_balls_faced=a.get("legal_balls"),
                         legal_balls_bowled=b.get("legal_balls"),scheduled_overs=info.get("overs"),target_runs=target.get("runs"),
                         target_overs=target.get("overs"),target_balls=target_balls,batting_run_rate=ra,opposition_run_rate=rb,
                         run_rate_differential=ra-rb if ra is not None and rb is not None else None,
                         extras=a.get("extras"),fours=a.get("fours"),sixes=a.get("sixes"),dots=a.get("dots"),
                         toss_winner=info.get("toss",{}).get("winner"),toss_decision=info.get("toss",{}).get("decision"),
                         batting_first=int(inns[0]["team"]==t) if inns else None,
                         margin_runs=outcome.get("by",{}).get("runs"),margin_wickets=outcome.get("by",{}).get("wickets"),
                         balls_remaining=target_balls-a["legal_balls"] if target_balls is not None and t==outcome.get("winner") and "wickets" in outcome.get("by",{}) else None,
                         result_method=outcome.get("method",""),rain_adjusted=int(outcome.get("method","") in ("D/L","DLS","VJD")),
                         regulation_tie=int(outcome.get("result")=="tie"),super_over=int(any(i.get("super_over") for i in data.get("innings",[])) or bool(outcome.get("eliminator"))),
                         powerplay_periods=len(inn["powerplays"]) if "powerplays" in inn else None,
                         supersub_recorded=int(bool(info.get("supersubs"))),miscounted_over=int(bool(inn.get("miscounted_overs"))) if inn else None,
                         match_number=info.get("event",{}).get("match_number"),stage=info.get("event",{}).get("stage",""))
                out[r["match_id"],t]=rec
    write("match_performance_features.csv",out.values())
    return out

