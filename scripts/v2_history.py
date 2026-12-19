"""Date-batched replay. Independent legacy reproduction and configurable Elo."""
from collections import defaultdict, Counter
from datetime import date
from itertools import groupby
from statistics import mean
from common import TEAMS


def elo_probability(a,b,advantage=0):
    return 1/(1+10**((b-a-advantage)/400))


def history(rows,k=20,advantage=0,retain=1,neutral_adjustment=False):
    ratings=dict.fromkeys(TEAMS,1500.)
    past=defaultdict(list)
    output={}
    snapshots={}
    season=None
    for day,g in groupby(sorted(rows,key=lambda r:(r["date"],r["match_id"])),key=lambda r:r["date"]):
        group=list(g)
        if season!=group[0]["season"]:
            avg=mean(ratings.values())
            ratings={t:avg+retain*(v-avg) for t,v in ratings.items()}
            season=group[0]["season"]
        snapshots[day]=ratings.copy()
        counts=Counter(t for r in group for t in (r["home_team"],r["away_team"]))
        pending=[]
        for r in group:
            h,a=r["home_team"],r["away_team"]
            bonus=advantage if neutral_adjustment or r["usual_home"]=="1" else 0
            p=elo_probability(ratings[h],ratings[a],bonus)
            for side,t,opp,prob in (("home",h,a,p),("away",a,h,1-p)):
                hist=past[t]
                within=[x for x in hist if x["season"]==season]
                complete=[x for x in within if x["match_score"] is not None]
                prior=within[-1] if within else {}
                result=r["result_status"]
                score=int(r["winner"]==t) if r["winner"] else 0.5 if result=="tie" else None
                delta=k*(score-prob) if score is not None else 0
                def days(d):return (date.fromisoformat(day)-date.fromisoformat(d)).days
                v=dict(match_id=r["match_id"],team_id=t,opponent_id=opp,season=season,local_match_date=day,
                       previous_career_fixture_id=hist[-1]["match_id"] if hist else None,
                       match_start_timestamp=r.get("scheduled_start_utc"),home_or_away_status=side,venue_id=r["venue_id"],
                       result_status=result,match_score=score,win_indicator=int(score==1) if score is not None else None,
                       loss_indicator=int(score==0) if score is not None else None,tie_indicator=r.get("regulation_tie"),
                       pre_match_elo=ratings[t],opponent_pre_match_elo=ratings[opp],pre_match_win_probability=prob,
                       post_match_elo=ratings[t]+delta,elo_change=delta,elo_difference=ratings[t]-ratings[opp],
                       season_entry=int(not within),team_fixtures_before=len(within),same_day_ambiguous=int(counts[t]>1),
                       team_fixtures_last7=sum(days(x["local_match_date"])<=7 for x in within),
                       home_fixtures_last7=sum(days(x["local_match_date"])<=7 and x["home_or_away_status"]=="home" for x in within))
                for label,items in (("fixture",within),("completed_fixture",complete),("home_fixture",[x for x in within if x["home_or_away_status"]=="home"]),("away_fixture",[x for x in within if x["home_or_away_status"]=="away"])):
                    v["previous_"+label+"_id"]=items[-1]["match_id"] if items else ""
                    v["days_since_previous_"+label]=days(items[-1]["local_match_date"]) if items else None
                for n in (3,5,10):
                    window=complete[-n:]
                    v[f"form{n}_scores"]="|".join(str(x["match_score"]) for x in window)
                    v[f"form{n}_n"]=len(window)
                    v[f"form{n}_mean"]=mean(x["match_score"] for x in window) if window else None
                w=complete[-5:]
                v["recent_opponent_elo"]=mean(x["opponent_pre_match_elo"] for x in w) if w else None
                v["recent_opponent_n"]=len(w)
                ew=None
                for x in complete: ew=x["match_score"] if ew is None else .35*x["match_score"]+.65*ew
                v.update(ew_form=ew,ew_n=len(complete))
                decided=[x for x in hist if x["match_score"] is not None]
                for label,items in (("career",decided),("season",complete),("home",[x for x in decided if x["home_or_away_status"]=="home"]),
                                    ("away",[x for x in decided if x["home_or_away_status"]=="away"]),("venue",[x for x in decided if x["venue_id"]==r["venue_id"]]),
                                    ("head_to_head",[x for x in decided if x["opponent_id"]==opp])):
                    v[label+"_n"]=len(items)
                    v[label+"_win_rate"]=mean(x["win_indicator"] for x in items) if items else None
                for flag,y in (("winning_streak",1),("losing_streak",0)):
                    n=0
                    for x in reversed(within):
                        if x["match_score"]!=y:break
                        n+=1
                    v[flag]=n
                output[r["match_id"],t]=v
                pending.append(v)
        for v in pending:
            ratings[v["team_id"]]+=v["elo_change"]
            past[v["team_id"]].append(v)
    return output,snapshots

